package service

import (
	"context"
	"errors"
	"testing"

	"github.com/Be4Die/game-developer-hub/moderation/internal/domain"
)

func TestCourseReview(t *testing.T) {
	for _, tc := range []struct {
		name string
		want domain.RequestStatus
		err  error
	}{
		{"approved", domain.RequestStatusApproved, nil},
		{"reason", domain.RequestStatusRejected, nil},
		{"empty", domain.RequestStatusInReview, domain.ErrEmptyReason},
		{"deployment", domain.RequestStatusInReview, domain.ErrDeployFailed},
		{"repeat", domain.RequestStatusApproved, domain.ErrInvalidStatus},
		{"second_moderator", domain.RequestStatusInReview, domain.ErrAlreadyClaimed},
	} {
		t.Run(tc.name, func(t *testing.T) {
			ctx := context.Background()
			svc, repo, _, pm := setupTestModerationService(t)
			req, err := svc.SubmitDraft(ctx, 100, "dev", domain.ProjectSnapshot{ProjectID: 100, TitleRu: "Пример", ActiveBuildVersion: "1.1.0"}, domain.RequestTypeProjectUpdate)
			if err != nil {
				t.Fatal(err)
			}
			if req.Status != domain.RequestStatusPending {
				t.Fatal(req.Status)
			}
			if _, err = svc.ClaimRequest(ctx, req.ID, "mod-1"); err != nil {
				t.Fatal(err)
			}
			switch tc.name {
			case "second_moderator":
				_, err = svc.ClaimRequest(ctx, req.ID, "mod-2")
			case "empty":
				_, err = svc.Reject(ctx, 100, "mod-1", " ", nil)
			case "reason":
				_, err = svc.Reject(ctx, 100, "mod-1", "Игра не запускается", nil)
			default:
				pm.deployFails = tc.name == "deployment"
				_, _, err = svc.Approve(ctx, 100, "mod-1", "")
				if tc.name == "repeat" && err == nil {
					_, _, err = svc.Approve(ctx, 100, "mod-1", "")
				}
			}
			if !errors.Is(err, tc.err) {
				t.Fatalf("got %v, want %v", err, tc.err)
			}
			final, e := repo.Get(ctx, req.ID)
			if e != nil {
				t.Fatal(e)
			}
			if final.Status != tc.want || final.ModeratorID != "mod-1" {
				t.Fatalf("status=%v, moderator=%v", final.Status, final.ModeratorID)
			}
			t.Logf("status=%v moderator=%s error=%v", final.Status, final.ModeratorID, err)
		})
	}
}
