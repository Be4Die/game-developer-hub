package service

import (
	"context"
	"fmt"
	"net"
	"time"

	"github.com/Be4Die/game-developer-hub/orchestrator/internal/domain"
	"github.com/Be4Die/game-developer-hub/orchestrator/internal/infrastructure/client/grpcnode"
	"github.com/Be4Die/game-developer-hub/orchestrator/internal/infrastructure/config"
)

const defaultStopTimeoutSec = 30

// InstanceService управляет жизненным циклом экземпляров игровых серверов.
type InstanceService struct {
	instanceRepo  domain.InstanceRepo
	instanceState domain.InstanceStateStore
	buildRepo     domain.BuildStorage
	nodeRepo      domain.NodeRepo
	nodeState     domain.NodeStateStore
	nodeClient    domain.NodeClient
	limits        config.LimitsConfig
	serviceRepo   domain.ManagedServiceRepo
	platformRepo  domain.PlatformAccessRepo
	startLocks    gameLocks
}

// NewInstanceService создаёт сервис управления инстансами.
func NewInstanceService(
	instanceRepo domain.InstanceRepo,
	instanceState domain.InstanceStateStore,
	buildRepo domain.BuildStorage,
	nodeRepo domain.NodeRepo,
	nodeState domain.NodeStateStore,
	nodeClient domain.NodeClient,
	limits config.LimitsConfig,
) *InstanceService {
	return &InstanceService{
		instanceRepo:  instanceRepo,
		instanceState: instanceState,
		buildRepo:     buildRepo,
		nodeRepo:      nodeRepo,
		nodeState:     nodeState,
		nodeClient:    nodeClient,
		limits:        limits,
	}
}

// WithServiceRepo задает репозиторий управляемых сервисов для автоматической инжекции переменных.
func (s *InstanceService) WithServiceRepo(r domain.ManagedServiceRepo) *InstanceService {
	s.serviceRepo = r
	return s
}

// WithPlatformAccessRepo задает репозиторий заявок на платформенные ноды.
func (s *InstanceService) WithPlatformAccessRepo(r domain.PlatformAccessRepo) *InstanceService {
	s.platformRepo = r
	return s
}

// StartInstanceParams содержит параметры запуска инстанса.
type StartInstanceParams struct {
	OwnerID          string
	GameID           int64
	BuildVersion     string
	Name             string
	PortAllocation   domain.PortAllocation
	ResourceLimits   *domain.ResourceLimits
	EnvVars          map[string]string
	Args             []string
	DeveloperPayload map[string]string
	MaxPlayers       *uint32
	NodePreference   string // "auto" или "node-<id>"
	// MaxInstances — предел экземпляров из политики игры; 0 — действует только
	// глобальный предел из конфигурации.
	MaxInstances int32
}

// StartInstance запускает новый экземпляр игрового сервера на доступной ноде.
// Проверяет лимит инстансов на игру, выбирает ноду с наименьшей загрузкой,
// запускает контейнер через gRPC и регистрирует метаданные.
// Запуски одной игры выполняются по очереди: проверка лимита и создание записи
// атомарны относительно друг друга, поэтому параллельные запросы не превышают лимит.
// При ошибке сохраняет целостность: откатывает запуск на ноде, если не удалось сохранить в PG.
// Возвращает ErrNoAvailableNode при отсутствии свободных нод, ErrNotFound при отсутствии билда.
func (s *InstanceService) StartInstance(ctx context.Context, params StartInstanceParams) (*domain.Instance, error) {
	// Шаг 1: проверка лимита инстансов на игру под блокировкой запуска этой игры.
	// Запись об инстансе создаётся только после ответа ноды, поэтому блокировка
	// держится до конца запуска.
	unlock := s.startLocks.lock(params.GameID)
	defer unlock()

	limit := s.limits.MaxInstancesPerGame
	if params.MaxInstances > 0 && int(params.MaxInstances) < limit {
		limit = int(params.MaxInstances)
	}
	count, err := s.instanceRepo.CountByGame(ctx, params.GameID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: count instances: %w", err)
	}
	if count >= limit {
		return nil, fmt.Errorf("InstanceService.StartInstance: max instances limit reached (%d)", limit)
	}

	// Шаг 2: загрузка билда.
	build, err := s.buildRepo.GetByVersion(ctx, params.GameID, params.BuildVersion)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: get build: %w", err)
	}

	// Шаг 3: выбор ноды.
	node, err := s.selectNodeForInstance(ctx, build, params.NodePreference)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: select node: %w", err)
	}

	// Обновляем адрес ноды для записи.
	nodeAddr := node.Address
	serverHost, _, err := net.SplitHostPort(nodeAddr)
	if err != nil {
		serverHost = nodeAddr
	}

	// Шаг 4: получаем ID из PostgreSQL заранее.
	nextID, err := s.instanceRepo.GetNextID(ctx)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: get next ID: %w", err)
	}

	// Шаг 5: запуск инстанса на ноде через gRPC с переданным ID.
	maxPlayers := build.MaxPlayers
	if params.MaxPlayers != nil {
		maxPlayers = *params.MaxPlayers
	}

	// Инжектируем подключение к базам данных/кэшам, если они развернуты для игры
	envVars := make(map[string]string)
	for k, v := range params.EnvVars {
		envVars[k] = v
	}

	if s.serviceRepo != nil {
		if services, err := s.serviceRepo.ListByGame(ctx, params.GameID); err == nil {
			for _, svc := range services {
				if svc.Status == domain.ServiceStatusRunning {
					switch svc.ServiceType {
					case domain.ServiceTypePostgres, domain.ServiceTypeMySQL:
						if _, ok := envVars["DATABASE_URL"]; !ok {
							envVars["DATABASE_URL"] = svc.ConnectionURI
						}
					case domain.ServiceTypeRedis:
						if _, ok := envVars["REDIS_URL"]; !ok {
							envVars["REDIS_URL"] = svc.ConnectionURI
						}
					case domain.ServiceTypeVolume:
						if _, ok := envVars["STORAGE_VOLUME_PATH"]; !ok {
							envVars["STORAGE_VOLUME_PATH"] = svc.VolumePath
						}
					}
				}
			}
		}
	}

	var allocatedCPU uint32
	var allocatedMem uint64

	if node.IsPlatform && s.platformRepo != nil {
		grant, err := s.platformRepo.GetGrant(ctx, params.GameID)
		if err != nil {
			return nil, fmt.Errorf("InstanceService.StartInstance: get platform grant: %w", err)
		}
		if !grant.IsActive {
			return nil, domain.ErrPlatformAccessRequired
		}

		reqLimits := params.ResourceLimits
		if reqLimits == nil {
			reqLimits = &domain.ResourceLimits{}
		}

		// 1. Проверка лимитов на отдельный инстанс (0 = unlim)
		if grant.MaxInstanceCPUMillis > 0 {
			if reqLimits.CPUMillis == nil {
				cp := grant.MaxInstanceCPUMillis
				reqLimits.CPUMillis = &cp
			} else if *reqLimits.CPUMillis > grant.MaxInstanceCPUMillis {
				return nil, fmt.Errorf("%w: requested CPU (%d millis) exceeds per-instance limit (%d millis)", domain.ErrPlatformQuotaExceeded, *reqLimits.CPUMillis, grant.MaxInstanceCPUMillis)
			}
		}

		if grant.MaxInstanceMemoryMB > 0 {
			maxMemBytes := grant.MaxInstanceMemoryMB * 1024 * 1024
			if reqLimits.MemoryBytes == nil {
				mb := maxMemBytes
				reqLimits.MemoryBytes = &mb
			} else if *reqLimits.MemoryBytes > maxMemBytes {
				return nil, fmt.Errorf("%w: requested memory (%d bytes) exceeds per-instance limit (%d bytes)", domain.ErrPlatformQuotaExceeded, *reqLimits.MemoryBytes, maxMemBytes)
			}
		}

		if reqLimits.CPUMillis != nil {
			allocatedCPU = *reqLimits.CPUMillis
		}
		if reqLimits.MemoryBytes != nil {
			allocatedMem = *reqLimits.MemoryBytes
		}

		// 2. Проверка суммарных проектных лимитов (0 = unlim)
		count, curCPU, curMem, err := s.platformRepo.GetActivePlatformUsage(ctx, params.GameID)
		if err == nil {
			if count >= grant.MaxInstances {
				return nil, domain.ErrPlatformQuotaExceeded
			}
			if grant.MaxTotalCPUMillis > 0 && curCPU+allocatedCPU > grant.MaxTotalCPUMillis {
				return nil, fmt.Errorf("%w: total CPU limit exceeded (allocated %d + new %d > limit %d millis)", domain.ErrPlatformQuotaExceeded, curCPU, allocatedCPU, grant.MaxTotalCPUMillis)
			}
			if grant.MaxTotalMemoryMB > 0 && curMem+allocatedMem > grant.MaxTotalMemoryMB*1024*1024 {
				return nil, fmt.Errorf("%w: total memory limit exceeded (allocated %d + new %d > limit %d bytes)", domain.ErrPlatformQuotaExceeded, curMem, allocatedMem, grant.MaxTotalMemoryMB*1024*1024)
			}
		}

		params.ResourceLimits = reqLimits
	}

	startReq := domain.StartInstanceRequest{
		GameID:           params.GameID,
		InstanceID:       nextID, // Передаём выделенный ID
		Name:             params.Name,
		Protocol:         build.Protocol,
		InternalPort:     build.InternalPort,
		PortAllocation:   params.PortAllocation,
		MaxPlayers:       maxPlayers,
		DeveloperPayload: params.DeveloperPayload,
		EnvVars:          envVars,
		Args:             params.Args,
		ResourceLimits:   params.ResourceLimits,
	}

	result, err := s.nodeClient.StartInstance(ctx, nodeAddr, node.APIToken, startReq)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: node StartInstance: %w", err)
	}

	// Шаг 6: запись метаданных в PG.
	now := time.Now()
	instance := &domain.Instance{
		ID:                   nextID,
		OwnerID:              params.OwnerID,
		NodeID:               node.ID,
		ServerBuildID:        build.ID,
		GameID:               params.GameID,
		Name:                 params.Name,
		BuildVersion:         params.BuildVersion,
		Protocol:             build.Protocol,
		HostPort:             result.HostPort,
		InternalPort:         build.InternalPort,
		Status:               domain.InstanceStatusStarting,
		MaxPlayers:           maxPlayers,
		DeveloperPayload:     params.DeveloperPayload,
		ServerAddress:        serverHost,
		AllocatedCPUMillis:   allocatedCPU,
		AllocatedMemoryBytes: allocatedMem,
		StartedAt:            now,
		CreatedAt:            now,
		UpdatedAt:            now,
	}

	if err := s.instanceRepo.Create(ctx, instance); err != nil {
		// Откат: останавливаем инстанс на ноде.
		_ = s.nodeClient.StopInstance(ctx, nodeAddr, node.APIToken, nextID, defaultStopTimeoutSec)
		return nil, fmt.Errorf("InstanceService.StartInstance: save instance: %w", err)
	}

	// Шаг 6: инициализация состояния в KV.
	if err := s.instanceState.SetStatus(ctx, instance.ID, domain.InstanceStatusRunning); err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: set KV status: %w", err)
	}

	targetAddr := fmt.Sprintf("%s:%d", serverHost, result.HostPort)
	if err := s.instanceState.SetEndpointRoute(ctx, instance.ID, targetAddr); err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: set endpoint route: %w", err)
	}

	// Обновляем счётчик активных инстансов на ноде.
	if err := s.incrementNodeInstanceCount(ctx, node.ID, 1); err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: update node count: %w", err)
	}

	// Финализируем статус.
	instance.Status = domain.InstanceStatusRunning
	if err := s.instanceRepo.Update(ctx, instance); err != nil {
		return nil, fmt.Errorf("InstanceService.StartInstance: update status to running: %w", err)
	}

	return instance, nil
}

// StopInstance останавливает экземпляр игрового сервера, обновляет статус в PostgreSQL
// и удаляет состояние из KV. Уменьшает счётчик активных инстансов на ноде.
// Возвращает ошибку, если instanceID не принадлежит указанной игре или владельцу.
func (s *InstanceService) StopInstance(ctx context.Context, ownerID string, gameID, instanceID int64, timeoutSec uint32) (*domain.Instance, error) {
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StopInstance: get instance: %w", err)
	}
	if instance.GameID != gameID {
		return nil, fmt.Errorf("InstanceService.StopInstance: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return nil, domain.ErrForbidden
	}

	// Определяем ноду для gRPC-вызова.
	node, err := s.nodeRepo.GetByID(ctx, instance.NodeID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StopInstance: get node: %w", err)
	}

	// gRPC остановка.
	if err := s.nodeClient.StopInstance(ctx, node.Address, node.APIToken, instanceID, timeoutSec); err != nil {
		if !grpcnode.IsGRPCNotFound(err) {
			return nil, fmt.Errorf("InstanceService.StopInstance: node StopInstance: %w", err)
		}
		// Нода не знает об инстансе — контейнер уже физически остановлен.
	}

	// Обновление статуса в PG (оставляем запись для истории).
	instance.Status = domain.InstanceStatusStopped
	instance.UpdatedAt = time.Now()
	if err := s.instanceRepo.Update(ctx, instance); err != nil {
		return nil, fmt.Errorf("InstanceService.StopInstance: update status: %w", err)
	}

	// Удаление из KV.
	if err := s.instanceState.Delete(ctx, instanceID); err != nil {
		return nil, fmt.Errorf("InstanceService.StopInstance: delete KV state: %w", err)
	}

	// Уменьшаем счётчик на ноде.
	if err := s.decrementNodeInstanceCount(ctx, node.ID); err != nil {
		return nil, fmt.Errorf("InstanceService.StopInstance: update node count: %w", err)
	}

	return instance, nil
}

// DeleteInstance удаляет экземпляр игрового сервера: останавливает контейнер на ноде,
// удаляет запись из PostgreSQL и состояние из KV. Уменьшает счётчик активных инстансов на ноде.
func (s *InstanceService) DeleteInstance(ctx context.Context, ownerID string, gameID, instanceID int64) error {
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return fmt.Errorf("InstanceService.DeleteInstance: get instance: %w", err)
	}
	if instance.GameID != gameID {
		return fmt.Errorf("InstanceService.DeleteInstance: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return domain.ErrForbidden
	}

	// Определяем ноду для gRPC-вызова.
	node, err := s.nodeRepo.GetByID(ctx, instance.NodeID)
	if err != nil {
		return fmt.Errorf("InstanceService.DeleteInstance: get node: %w", err)
	}

	// gRPC удаление на ноде.
	if err := s.nodeClient.DeleteInstance(ctx, node.Address, node.APIToken, instanceID); err != nil {
		if !grpcnode.IsGRPCNotFound(err) {
			return fmt.Errorf("InstanceService.DeleteInstance: node DeleteInstance: %w", err)
		}
		// Нода не знает об инстансе — контейнер уже физически удалён.
		// Продолжаем очистку локального состояния.
	}

	// Удаление из PostgreSQL.
	if err := s.instanceRepo.Delete(ctx, instanceID); err != nil {
		return fmt.Errorf("InstanceService.DeleteInstance: delete from repo: %w", err)
	}

	// Удаление из KV.
	if err := s.instanceState.Delete(ctx, instanceID); err != nil {
		return fmt.Errorf("InstanceService.DeleteInstance: delete KV state: %w", err)
	}

	// Уменьшаем счётчик на ноде.
	if err := s.decrementNodeInstanceCount(ctx, node.ID); err != nil {
		return fmt.Errorf("InstanceService.DeleteInstance: update node count: %w", err)
	}

	return nil
}

// RestartInstance перезапускает инстанс через docker restart на ноде.
func (s *InstanceService) RestartInstance(ctx context.Context, ownerID string, gameID, instanceID int64) (*domain.Instance, error) {
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.RestartInstance: get instance: %w", err)
	}
	if instance.GameID != gameID {
		return nil, fmt.Errorf("InstanceService.RestartInstance: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return nil, domain.ErrForbidden
	}

	node, err := s.nodeRepo.GetByID(ctx, instance.NodeID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.RestartInstance: get node: %w", err)
	}

	if err := s.nodeClient.RestartInstance(ctx, node.Address, node.APIToken, instanceID, 30); err != nil {
		return nil, fmt.Errorf("InstanceService.RestartInstance: node RestartInstance: %w", err)
	}

	instance.Status = domain.InstanceStatusRunning
	instance.UpdatedAt = time.Now()
	if err := s.instanceRepo.Update(ctx, instance); err != nil {
		return nil, fmt.Errorf("InstanceService.RestartInstance: update status: %w", err)
	}
	if err := s.instanceState.SetStatus(ctx, instance.ID, domain.InstanceStatusRunning); err != nil {
		return nil, fmt.Errorf("InstanceService.RestartInstance: set KV status: %w", err)
	}
	targetAddr := fmt.Sprintf("%s:%d", instance.ServerAddress, instance.HostPort)
	_ = s.instanceState.SetEndpointRoute(ctx, instance.ID, targetAddr)

	return instance, nil
}

// ResumeInstance запускает остановленный инстанс (docker start на ноде).
func (s *InstanceService) ResumeInstance(ctx context.Context, ownerID string, gameID, instanceID int64) (*domain.Instance, error) {
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: get instance: %w", err)
	}
	if instance.GameID != gameID {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return nil, domain.ErrForbidden
	}

	node, err := s.nodeRepo.GetByID(ctx, instance.NodeID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: get node: %w", err)
	}

	if err := s.nodeClient.StartStoppedInstance(ctx, node.Address, node.APIToken, instanceID); err != nil {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: node StartStoppedInstance: %w", err)
	}

	instance.Status = domain.InstanceStatusRunning
	instance.UpdatedAt = time.Now()
	if err := s.instanceRepo.Update(ctx, instance); err != nil {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: update status: %w", err)
	}
	if err := s.instanceState.SetStatus(ctx, instance.ID, domain.InstanceStatusRunning); err != nil {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: set KV status: %w", err)
	}
	targetAddr := fmt.Sprintf("%s:%d", instance.ServerAddress, instance.HostPort)
	_ = s.instanceState.SetEndpointRoute(ctx, instance.ID, targetAddr)
	if err := s.incrementNodeInstanceCount(ctx, node.ID, 1); err != nil {
		return nil, fmt.Errorf("InstanceService.ResumeInstance: update node count: %w", err)
	}

	return instance, nil
}

// ListInstances возвращает список инстансов пользователя с обогащением из KV.
func (s *InstanceService) ListInstances(ctx context.Context, ownerID string, gameID int64, status *domain.InstanceStatus) ([]*EnrichedInstance, error) {
	instances, err := s.instanceRepo.ListByGame(ctx, gameID, status)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.ListInstances: %w", err)
	}

	result := make([]*EnrichedInstance, 0, len(instances))
	for _, inst := range instances {
		if ownerID != "" && inst.OwnerID != ownerID {
			continue
		}

		enriched := &EnrichedInstance{Instance: inst, Status: inst.Status} // Default to PG status

		// Обогащение из KV - переопределяем если найдено
		st, err := s.instanceState.GetStatus(ctx, inst.ID)
		if err == nil {
			enriched.Status = st
		}

		pc, err := s.instanceState.GetPlayerCount(ctx, inst.ID)
		if err == nil {
			enriched.PlayerCount = &pc
		}

		result = append(result, enriched)
	}

	return result, nil
}

// GetInstance возвращает инстанс с обогащением из KV.
func (s *InstanceService) GetInstance(ctx context.Context, ownerID string, gameID, instanceID int64) (*EnrichedInstance, error) {
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.GetInstance: %w", err)
	}
	if instance.GameID != gameID {
		return nil, fmt.Errorf("InstanceService.GetInstance: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return nil, domain.ErrForbidden
	}

	enriched := &EnrichedInstance{
		Instance: instance,
		Status:   instance.Status, // Default to PG status
	}

	// Проверяем KV статус - если найден, используем его
	st, err := s.instanceState.GetStatus(ctx, instanceID)
	if err == nil {
		enriched.Status = st
	}

	pc, err := s.instanceState.GetPlayerCount(ctx, instanceID)
	if err == nil {
		enriched.PlayerCount = &pc
	}

	return enriched, nil
}

// StreamInstanceLogs возвращает поток журналов инстанса.
// Caller обязан закрыть stream после использования.
// Возвращает ошибку, если инстанс не найден или не запущен на ноде.
func (s *InstanceService) StreamInstanceLogs(ctx context.Context, ownerID string, gameID, instanceID int64, req domain.StreamLogsRequest) (domain.LogStream, error) {
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StreamInstanceLogs: get instance: %w", err)
	}
	if instance.GameID != gameID {
		return nil, fmt.Errorf("InstanceService.StreamInstanceLogs: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return nil, domain.ErrForbidden
	}

	// Проверяем, что инстанс не остановлен - логи доступны только для running инстансов
	if instance.Status == domain.InstanceStatusStopped || instance.Status == domain.InstanceStatusCrashed {
		return nil, fmt.Errorf("InstanceService.StreamInstanceLogs: instance %d is not running (status: %s)", instanceID, instance.Status)
	}

	node, err := s.nodeRepo.GetByID(ctx, instance.NodeID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StreamInstanceLogs: get node: %w", err)
	}

	stream, err := s.nodeClient.StreamLogs(ctx, node.Address, node.APIToken, req)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.StreamInstanceLogs: node StreamLogs: %w", err)
	}

	return stream, nil
}

// GetInstanceUsage возвращает метрики потребления ресурсов инстанса.
// Сначала пробует KV (быстро), fallback — gRPC на ноду.
func (s *InstanceService) GetInstanceUsage(ctx context.Context, ownerID string, gameID, instanceID int64) (*domain.ResourceUsage, error) {
	// Пробуем KV.
	usage, err := s.instanceState.GetUsage(ctx, instanceID)
	if err == nil {
		return usage, nil
	}

	// Fallback: gRPC на ноду.
	instance, err := s.instanceRepo.GetByID(ctx, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.GetInstanceUsage: get instance: %w", err)
	}
	if instance.GameID != gameID {
		return nil, fmt.Errorf("InstanceService.GetInstanceUsage: instance %d does not belong to game %d", instanceID, gameID)
	}
	if ownerID != "" && instance.OwnerID != ownerID {
		return nil, domain.ErrForbidden
	}

	// Не пытаемся получить usage если инстанс не запущен
	if instance.Status != domain.InstanceStatusRunning && instance.Status != domain.InstanceStatusStarting {
		return &domain.ResourceUsage{}, nil
	}

	node, err := s.nodeRepo.GetByID(ctx, instance.NodeID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.GetInstanceUsage: get node: %w", err)
	}

	// Проверяем что нода онлайн
	if node.Status != domain.NodeStatusOnline {
		return &domain.ResourceUsage{}, nil
	}

	usage, err = s.nodeClient.GetInstanceUsage(ctx, node.Address, node.APIToken, instanceID)
	if err != nil {
		return nil, fmt.Errorf("InstanceService.GetInstanceUsage: node GetInstanceUsage: %w", err)
	}

	return usage, nil
}

// EnrichedInstance — инстанс с данными из KV.
type EnrichedInstance struct {
	*domain.Instance
	Status      domain.InstanceStatus // из KV
	PlayerCount *uint32               // из KV
}

// selectNodeForInstance выбирает ноду с наименьшей загрузкой.
// Если nodePreference = "auto" — выбирает наименее загруженную подходящую онлайн-ноду.
// Если nodePreference = "node-<id>" — выбирает конкретную ноду (должна быть online).
func (s *InstanceService) selectNodeForInstance(ctx context.Context, build *domain.ServerBuild, nodePreference string) (*domain.Node, error) {
	// Проверяем статус доступа к серверам платформы
	hasPlatformAccess := false
	var platformGrant *domain.PlatformGrant
	if s.platformRepo != nil && build != nil && build.GameID > 0 {
		if has, grant, err := s.platformRepo.HasApprovedAccess(ctx, build.GameID); err == nil && has {
			hasPlatformAccess = true
			platformGrant = grant
		}
	}

	// Если указана конкретная нода — проверяем её доступность
	if nodePreference != "" && nodePreference != "auto" {
		var nodeID int64
		if _, err := fmt.Sscanf(nodePreference, "node-%d", &nodeID); err == nil && nodeID > 0 {
			node, err := s.nodeRepo.GetByID(ctx, nodeID)
			if err != nil {
				return nil, domain.ErrNoAvailableNode
			}
			if node.Status != domain.NodeStatusOnline {
				return nil, domain.ErrNoAvailableNode
			}

			// Если нода платформенная — проверяем наличие доступа и квоту
			if node.IsPlatform {
				if !hasPlatformAccess {
					return nil, domain.ErrPlatformAccessRequired
				}
				if s.platformRepo != nil && build != nil && platformGrant != nil {
					count, allocCPU, allocMem, _ := s.platformRepo.GetActivePlatformUsage(ctx, build.GameID)
					if count >= platformGrant.MaxInstances {
						return nil, domain.ErrPlatformQuotaExceeded
					}
					if platformGrant.MaxTotalCPUMillis > 0 && allocCPU >= platformGrant.MaxTotalCPUMillis {
						return nil, domain.ErrPlatformQuotaExceeded
					}
					if platformGrant.MaxTotalMemoryMB > 0 && allocMem >= platformGrant.MaxTotalMemoryMB*1024*1024 {
						return nil, domain.ErrPlatformQuotaExceeded
					}
				}
			} else if build != nil && build.OwnerID != "" && node.OwnerID != "" && node.OwnerID != build.OwnerID {
				// Личная нода другого пользователя недоступна
				return nil, domain.ErrForbidden
			}

			return node, nil
		}
	}

	// Автоматический выбор ноды
	nodes, err := s.nodeRepo.List(ctx, nil)
	if err != nil {
		return nil, fmt.Errorf("selectNodeForInstance: list nodes: %w", err)
	}

	canUsePlatform := false
	if hasPlatformAccess && s.platformRepo != nil && build != nil && platformGrant != nil {
		count, allocCPU, allocMem, _ := s.platformRepo.GetActivePlatformUsage(ctx, build.GameID)
		canUsePlatform = count < platformGrant.MaxInstances
		if platformGrant.MaxTotalCPUMillis > 0 && allocCPU >= platformGrant.MaxTotalCPUMillis {
			canUsePlatform = false
		}
		if platformGrant.MaxTotalMemoryMB > 0 && allocMem >= platformGrant.MaxTotalMemoryMB*1024*1024 {
			canUsePlatform = false
		}
	}

	var best *domain.Node
	bestLoad := ^uint32(0)

	for _, n := range nodes {
		if n.Status != domain.NodeStatusOnline {
			continue
		}

		// Исключаем ноды хранения (Storage) из автоматического подбора compute-нагрузок
		if n.Role == domain.NodeRoleStorage {
			continue
		}

		if n.IsPlatform {
			if !canUsePlatform {
				continue
			}
		} else {
			// Личная нода: проверяем принадлежность владельцу билда
			if build != nil && build.OwnerID != "" && n.OwnerID != "" && n.OwnerID != build.OwnerID {
				continue
			}
		}

		load, err := s.nodeState.GetActiveInstanceCount(ctx, n.ID)
		if err != nil {
			load = 0
		}

		if load < bestLoad {
			bestLoad = load
			best = n
		}
	}

	if best == nil {
		if !hasPlatformAccess {
			return nil, domain.ErrPlatformAccessRequired
		}
		return nil, domain.ErrNoAvailableNode
	}

	return best, nil
}

// decrementNodeInstanceCount уменьшает счётчик активных инстансов на ноде.
func (s *InstanceService) decrementNodeInstanceCount(ctx context.Context, nodeID int64) error {
	current, err := s.nodeState.GetActiveInstanceCount(ctx, nodeID)
	if err != nil {
		current = 0
	}

	if current > 0 {
		current--
	}

	return s.nodeState.SetActiveInstanceCount(ctx, nodeID, current)
}

// incrementNodeInstanceCount изменяет счётчик активных инстансов на ноде.
func (s *InstanceService) incrementNodeInstanceCount(ctx context.Context, nodeID int64, delta int) error {
	current, err := s.nodeState.GetActiveInstanceCount(ctx, nodeID)
	if err != nil {
		current = 0
	}

	var newVal uint32
	if delta < 0 {
		d := uint32(-delta) //nolint:gosec // delta проверяется на < 0
		if d > current {
			newVal = 0
		} else {
			newVal = current - d
		}
	} else {
		newVal = current + uint32(delta) //nolint:gosec // delta >= 0
	}

	return s.nodeState.SetActiveInstanceCount(ctx, nodeID, newVal)
}

// LogStreamReader адаптер: domain.LogStream → io.Reader (для SSE).
type LogStreamReader struct {
	Stream domain.LogStream
}

// Read читает следующую журнальную запись в формате JSON.
func (r *LogStreamReader) Read(p []byte) (int, error) {
	entry, err := r.Stream.Recv()
	if err != nil {
		return 0, err
	}

	// Простой формат: "timestamp source message\n"
	line := fmt.Sprintf("%s [%s] %s\n",
		entry.Timestamp.Format(time.RFC3339),
		entry.Source,
		entry.Message,
	)

	return copy(p, line), nil
}
