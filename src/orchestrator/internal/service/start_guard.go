package service

import "sync"

// gameLocks выдаёт мьютекс запуска экземпляров для каждой игры.
// Пока запуск держит мьютекс, проверка предела и создание записи об экземпляре
// выполняются как одна операция: параллельные запуски той же игры ждут и
// видят уже созданную запись. Нулевое значение готово к использованию.
type gameLocks struct {
	mu    sync.Mutex
	locks map[int64]*sync.Mutex
}

// lock захватывает мьютекс игры и возвращает функцию его освобождения.
func (g *gameLocks) lock(gameID int64) (unlock func()) {
	g.mu.Lock()
	if g.locks == nil {
		g.locks = make(map[int64]*sync.Mutex)
	}
	m, ok := g.locks[gameID]
	if !ok {
		m = &sync.Mutex{}
		g.locks[gameID] = m
	}
	g.mu.Unlock()

	m.Lock()
	return m.Unlock
}

// pendingStarts считает фоновые запуски экземпляров по играм, которые уже
// приняты к исполнению, но ещё не завершились. Запись об экземпляре появляется
// только после ответа узла, поэтому без такого учёта каждый проход цикла или
// запрос обнаружения считал бы, что экземпляров нет, и запускал бы новые.
// Нулевое значение готово к использованию.
type pendingStarts struct {
	mu sync.Mutex
	n  map[int64]int
}

// add изменяет число незавершённых запусков игры на delta.
func (p *pendingStarts) add(gameID int64, delta int) {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.n == nil {
		p.n = make(map[int64]int)
	}
	p.n[gameID] += delta
	if p.n[gameID] <= 0 {
		delete(p.n, gameID)
	}
}

// get возвращает число незавершённых запусков игры.
func (p *pendingStarts) get(gameID int64) int {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.n[gameID]
}

// tryAcquire учитывает запуск, только если для игры нет других незавершённых
// запусков. Возвращает false, если запуск уже идёт.
func (p *pendingStarts) tryAcquire(gameID int64) bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.n[gameID] > 0 {
		return false
	}
	if p.n == nil {
		p.n = make(map[int64]int)
	}
	p.n[gameID] = 1
	return true
}
