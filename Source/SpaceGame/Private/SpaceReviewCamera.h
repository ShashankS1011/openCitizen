#pragma once

#include "Camera/CameraActor.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Tickable.h"

// AutoQA writes movement commands before the pawn ticks. A tracking shot must
// use the position *after* this movement. Otherwise the framing error is one
// frame's travel, which oscillates with frame time even at constant speed.
// UWorld ticks FTickableGameObject after physics and before UpdateCameraManager.
// Only the review camera uses this hook. Gameplay POVs keep their own CalcCamera.
namespace SpaceReviewCamera
{
	class FEndOfMovement final : public FTickableGameObject
	{
	public:
		static FEndOfMovement& Get()
		{
			static FEndOfMovement Instance;
			return Instance;
		}

		void Schedule(UWorld* InWorld, TUniqueFunction<void()>&& InShot)
		{
			World = InWorld;
			Frame = GFrameCounter;
			Shot = MoveTemp(InShot);
		}

		virtual UWorld* GetTickableGameObjectWorld() const override { return World.Get(); }
		virtual bool IsTickable() const override { return Frame == GFrameCounter && !!Shot; }
		virtual TStatId GetStatId() const override
		{
			RETURN_QUICK_DECLARE_CYCLE_STAT(SpaceReviewCamera, STATGROUP_Tickables);
		}
		virtual void Tick(float) override
		{
			TUniqueFunction<void()> Compose = MoveTemp(Shot);
			if (Compose && Frame == GFrameCounter) { Compose(); }
		}
	private:
		TWeakObjectPtr<UWorld> World;
		uint64 Frame = 0;
		TUniqueFunction<void()> Shot;
	};

	// Exactly one lens per take. The callback owns its parameters, and may be
	// discarded when a take is interrupted or the world is being torn down.
	template<class T, class F>
	void Track(ACameraActor& Camera, T& Subject, F Compose)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSideCamera"));
		if (bPrior)
		{
			Compose(Camera, Subject);
			return;
		}
		FEndOfMovement::Get().Schedule(Camera.GetWorld(),
			[Lens=TWeakObjectPtr<ACameraActor>(&Camera), Actor=TWeakObjectPtr<T>(&Subject), Compose=MoveTemp(Compose)]()
			{
				ACameraActor* View = Lens.Get();
				T* Target = Actor.Get();
				if (View && Target && View->GetWorld() == Target->GetWorld()) { Compose(*View, *Target); }
			});
	}
}

