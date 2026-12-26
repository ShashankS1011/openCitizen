#pragma once

#include "UObject/UObjectIterator.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "SpaceSite.h"

/** A review camera that keeps one person in clear view, from ahead of them where it can: it goes along with them, and cuts only when something comes between. */
struct FSpaceChaseShot
{
	/** Nothing between the lens and the point, looked at from both ends: walls are drawn and met on one side only, and from
	 * inside one a single look goes out through it as if it were not there. Slack: what may touch the point itself. */
	static bool Open(const UWorld& World, const FVector& Eye, const FVector& Point, const AActor* Who, const double Slack = 22.)
	{
		FCollisionQueryParams Query(SCENE_QUERY_STAT(ClearShot), true, Who);
		// (The player stands where the lens is.)
		if (const APlayerController* Player = World.GetFirstPlayerController(); Player && Player->GetPawn()) { Query.AddIgnoredActor(Player->GetPawn()); }
		const double Whole = FVector::Dist(Eye, Point);
		FHitResult Met;
		if (World.LineTraceSingleByChannel(Met, Eye, Point, ECC_Visibility, Query) && Met.Distance < Whole-Slack) { return false; }
		const FVector From = Point+(Eye-Point).GetSafeNormal()*FMath::Min(Slack, Whole*.5);
		return !World.LineTraceSingleByChannel(Met, From, Eye, ECC_Visibility, Query);
	}

	/** Also cut when they have turned their back on the lens for a while. */
	bool bFromAhead = false;
	/** Which way is up, for somebody who may be lying down. */
	FVector Upright = FVector::ZeroVector;
	/** By where their head, chest, hips and knee are now, not where they would be standing: somebody down behind a wall is looked at from the open side of it. */
	bool bByBody = false;

	/** Where those are whom they have to do with. Set, the lens goes behind their shoulder and has both in the picture: somebody aiming at nothing one can see is a mime. */
	FVector Toward = FVector::ZeroVector;

	/** Stands where it is and only turns after them, until they are too far or hidden: carried along at their side it went through whatever they passed. */
	bool bStays = false;

	/** The work of the hands is what it is for: a place that shows them counts for more. */
	bool bHands = false;

	/** Inside something that can be seen and not felt? Much of what stands about in a shop has no collision. */
	static bool Amid(const UWorld& World, const FVector& Eye)
	{
		for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
		{
			if (It->GetWorld() != &World || !It->IsRegistered() || !It->IsVisible() || !It->GetStaticMesh()) { continue; }
			const auto In = [&](const FTransform& At)
			{
				const FBox Box = It->GetStaticMesh()->GetBoundingBox();
				const FVector Scale = At.GetScale3D().GetAbs(), Size = Box.GetSize()*Scale;
				if (Size.GetMax() > 420. || Size.GetMax() < 12.) { return false; }
				return Box.ExpandBy(FVector(24.)/Scale.ComponentMax(FVector(.01))).IsInside(At.InverseTransformPosition(Eye));
			};
			if (FVector::DistSquared(It->Bounds.Origin, Eye) > FMath::Square(It->Bounds.SphereRadius+60.)) { continue; }
			if (const UInstancedStaticMeshComponent* Many = ::Cast<UInstancedStaticMeshComponent>(*It))
			{
				for (const int32 I : Many->GetInstancesOverlappingSphere(Eye, 60.f, true)) { FTransform At; if (Many->GetInstanceTransform(I, At, true) && In(At)) { return true; } }
			}
			else if (In(It->GetComponentTransform())) { return true; }
		}
		return false;
	}

	/** What stands round somebody that can be seen and not felt, so that a line to them can be checked against it. */
	struct FVeil { FTransform At; FBox Box = FBox(ForceInit); };
	static void Veils(const UWorld& World, const FVector& Feet, const double Reach, TArray<FVeil>& Out)
	{
		for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
		{
			if (It->GetWorld() != &World || !It->IsRegistered() || !It->IsVisible() || !It->GetStaticMesh() || (It->GetCollisionResponseToChannel(ECC_Visibility) == ECR_Block && It->IsQueryCollisionEnabled())) { continue; }
			if (FVector::DistSquared(It->Bounds.Origin, Feet) > FMath::Square(It->Bounds.SphereRadius+Reach)) { continue; }
			const FBox Box = It->GetStaticMesh()->GetBoundingBox();
			const auto Add = [&](const FTransform& At)
			{
				const FVector Size = Box.GetSize()*At.GetScale3D().GetAbs();
				if (Size.GetMax() > 14. && Size.GetMax() < 700. && FVector::Dist(At.TransformPosition(Box.GetCenter()), Feet) < Reach+.5*Size.Size()) { Out.Add({At, Box}); }
			};
			if (const UInstancedStaticMeshComponent* Many = ::Cast<UInstancedStaticMeshComponent>(*It))
			{
				for (const int32 I : Many->GetInstancesOverlappingSphere(Feet, static_cast<float>(Reach), true)) { FTransform At; if (Many->GetInstanceTransform(I, At, true)) { Add(At); } }
			}
			else { Add(It->GetComponentTransform()); }
		}
	}
	static int32 Veiled(const TArray<FVeil>& Veils, const FVector& Eye, const FVector& Point)
	{
		int32 Many = 0;
		for (const FVeil& One : Veils)
		{
			const FVector A = One.At.InverseTransformPosition(Eye), B = One.At.InverseTransformPosition(Point);
			// (What they stand in or hold touches the point itself: that hides nothing.)
			Many += !One.Box.IsInside(B) && FMath::LineBoxIntersection(One.Box, A, B, B-A);
		}
		return Many;
	}

	/** How much of the picture is something right before the lens, of six looks spread over it: the person was in clear view past the edge of a panel that filled the rest. */
	static int32 Crowded(const UWorld& World, const TArray<FVeil>& Veils, const FVector& Eye, const FVector& Aim, const FVector& Up, const AActor* Who)
	{
		FCollisionQueryParams Query(SCENE_QUERY_STAT(CrowdedShot), true, Who);
		if (const APlayerController* Player = World.GetFirstPlayerController(); Player && Player->GetPawn()) { Query.AddIgnoredActor(Player->GetPawn()); }
		const FVector Look = (Aim-Eye).GetSafeNormal(), Side = (Up^Look).GetSafeNormal();
		int32 Many = 0;
		for (const double Turn : {-22., 0., 22.}) for (const double Tilt : {-9., 9.})
		{
			const FVector End = Eye+Look.RotateAngleAxis(Tilt, Side).RotateAngleAxis(Turn, Up)*175.;
			FHitResult Met;
			Many += World.LineTraceSingleByChannel(Met, Eye, End, ECC_Visibility, Query) || Veiled(Veils, Eye, End) > 0;
		}
		return Many;
	}

	/** The next one starts from a new place: another lens had the picture meanwhile. */
	void Anew() { Subject = nullptr; bHadBoth = false; }

	void Step(ACameraActor& Camera, const ASpaceNpc& Who, const double Dt, const double Near = 310., const double Far = 430., const float Fov = 58.f)
	{
		const FVector Up = UpOf(Who), Feet = Who.FloorPoint(), Ahead = FVector::VectorPlaneProject(Who.GetActorForwardVector(), Up).GetSafeNormal(1.e-3, Who.GetActorUpVector());
		if (Subject != &Who) { Subject = &Who; Offset = FVector::ZeroVector; Middle = Feet; }
		// (Fallen, they lie a metre from where they stood and a metre lower than the lens looked: at the bottom edge of the picture, or out of it.)
		FVector Lie = Feet;
		double Lies = 0.;
		if (const USkeletalMeshComponent* Body = bByBody ? Who.BodyMesh() : nullptr; Body && Body->DoesSocketExist(TEXT("spine_04")))
		{
			const FVector Hips = Body->GetSocketLocation(TEXT("pelvis")), Half = (Hips+Body->GetSocketLocation(TEXT("head")))*.5;
			Lies = 1.-FMath::SmoothStep(30., 62., (Half-Feet) | Up);
			Lie = Feet+FVector::VectorPlaneProject(Half-Feet, Up)*Lies;
		}
		Lower = FMath::FInterpTo(Lower, 58.*Lies, Dt, 4.);
		Middle = FMath::VInterpTo(Middle, Lie, static_cast<float>(Dt), 6.f);
		if (bStays && !Offset.IsNearlyZero())
		{
			Offset = StandsAt-Feet;
			const double Away = FVector::VectorPlaneProject(Offset, Up).Size();
			// (Any nearer, and their head is out of the picture.)
			if (Away < 230. || Away > Far+190.) { Hidden = 9.; }
		}
		const bool bBoth = !Toward.IsNearlyZero();
		if (bBoth != bHadBoth) { bHadBoth = bBoth; Hidden = 9.; }
		const FVector There = bBoth ? FVector::VectorPlaneProject(Toward-Feet, Up).GetSafeNormal(1.e-3, Ahead) : Ahead;
		Hidden = Hidden > 8. ? Hidden : !Offset.IsNearlyZero() && (Seen(Who, Feet+Offset) < 3.
			// (Or behind something that can be seen and not felt.)
			|| (bStays && (Veiled(Kept, Feet+Offset, Feet+Up*158.)+Veiled(Kept, Feet+Offset, Feet+Up*108.) > 1
				|| Crowded(*Who.GetWorld(), Kept, Feet+Offset, Feet+Up*88., Up, &Who) > 1))) ? Hidden+Dt : 0.; // (two of six: a third of the picture was the edge of a shelf)
		const double Bear = bByBody && !Upright.IsNearlyZero() ? .35 : .5;
		Since += Dt;
		const bool bBack = bFromAhead && !Offset.IsNearlyZero() && FVector::VectorPlaneProject(Offset, Up).GetSafeNormal().Dot(Ahead) < -.35;
		Turned = bBack ? Turned+Dt : 0.;
		if (Offset.IsNearlyZero() || Hidden > Bear || (Turned > 1.1 && Since > 2.5))
		{
			double Best = -1.e9;
			// (With the sun behind the lens. Into the shaded side of somebody, the picture is brightened until all else is white.)
			FVector Sun = FVector::ZeroVector;
			if (bByBody) { for (TActorIterator<ADirectionalLight> It(Who.GetWorld()); It; ++It) { Sun = FVector::VectorPlaneProject(It->GetActorForwardVector(), Up).GetSafeNormal(); break; } }
			FVector Pick = Ahead*Near+Up*150.;
			TArray<FVeil> Round;
			if (bStays) { Veils(*Who.GetWorld(), Feet, Far+40., Round); }
			for (int32 I = 0; I < 24; ++I)
			{
				const FVector Out = Ahead.RotateAngleAxis(I*15., Up);
				for (const double Way : {Near, .5*(Near+Far), Far}) for (const double High : {135., 175., 225.})
				{
					const FVector Eye = Out*Way+Up*High;
					const double Turn = I*15. > 180. ? 360.-I*15. : I*15.;
					// Three quarters on is best; straight ahead of them hides what the hands do, behind them hides everything.
					double Score = 2.2*Seen(Who, Feet+Eye)-FMath::Abs(Turn-42.)*.030-(High > 200. ? .7 : 0.)-(Way < Near+1. ? .3 : 0.)-.9*(Out | Sun);
					Score = !bBoth ? Score : 2.2*Seen(Who, Feet+Eye)-FMath::Abs(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(-(Out | There), -1., 1.)))-40.)*.05-(High < 150. ? .5 : 0.)-.3*(Out | Sun)+(Open(*Who.GetWorld(), Feet+Eye, Toward+Up*125., &Who, 90.) ? 2.5 : 0.);
					// (The head where it really is: whoever bends over their work had it behind a post.)
					if (bHands && Who.BodyMesh()) { const FVector Head = Who.BodyMesh()->GetSocketLocation(TEXT("head"))+Up*8.; Score += Open(*Who.GetWorld(), Feet+Eye, Head, &Who) && !Veiled(Round, Feet+Eye, Head) ? 0. : -4.; }
					if (bHands && Who.BodyMesh()) { for (const TCHAR* Hand : {TEXT("hand_l"), TEXT("hand_r")}) { const FVector Held = Who.BodyMesh()->GetSocketLocation(Hand); Score += Open(*Who.GetWorld(), Feet+Eye, Held, &Who) && !Veiled(Round, Feet+Eye, Held) ? 1.8 : 0.; } }
					if (!Round.IsEmpty() && Score > Best) { Score -= 2.5*Veiled(Round, Feet+Eye, Feet+Up*158.)+1.5*Veiled(Round, Feet+Eye, Feet+Up*108.); }
					if (bStays && Score > Best) { Score -= 1.3*Crowded(*Who.GetWorld(), Round, Feet+Eye, Feet+Up*88., Up, &Who); }
					if (Score > Best && (!bStays || !Amid(*Who.GetWorld(), Feet+Eye))) { Best = Score; Pick = Eye; }
				}
			}
			Offset = Pick; Hidden = 0.; Since = 0.; Turned = 0.;
			StandsAt = Feet+Pick;
			if (bStays) { Middle = Feet; Kept = MoveTemp(Round); }
			// (A jump is a cut, and has to be said: what was hidden a moment ago is otherwise drawn a frame late, first a cap and then its wearer.)
			if (const APlayerController* Player = Who.GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager) { Player->PlayerCameraManager->SetGameCameraCutThisFrame(); }
		}
		const FVector Eye = bStays ? StandsAt : Middle+Offset;
		// (From nearer it looks a little higher: the head stays in the picture, the feet need not.)
		const double Close = FMath::Clamp((330.-FVector::VectorPlaneProject(Eye-Middle, Up).Size())/100., 0., 1.);
		FVector At = Middle+Up*(88.-Lower+(bStays || !bByBody ? 32.*Close : 0.));
		if (bBoth)
		{
			// Half way between the two, as far as the nearer one stays in the picture.
			const FVector One = FVector::VectorPlaneProject(At-Eye, Up).GetSafeNormal(), Two = FVector::VectorPlaneProject(Toward-Eye, Up).GetSafeNormal();
			const double Between = FMath::RadiansToDegrees(FMath::Atan2((One^Two) | Up, One | Two));
			Turns = FMath::FInterpTo(Hidden == 0. && Since < Dt*1.5 ? FMath::Clamp(Between*.5, -Fov*.31, Fov*.31) : Turns, FMath::Clamp(Between*.5, -Fov*.31, Fov*.31), Dt, 2.5);
			At = Eye+(At-Eye).RotateAngleAxis(Turns, Up);
		}
		Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(At-Eye, Up).ToQuat());
		Camera.GetCameraComponent()->SetFieldOfView(Fov);
	}

private:
	FVector UpOf(const ASpaceNpc& Who) const { return Upright.IsNearlyZero() ? Who.GetActorUpVector() : Upright; }

	double Seen(const ASpaceNpc& Who, const FVector& Eye) const
	{
		const UWorld* World = Who.GetWorld();
		const FVector Up = UpOf(Who), Feet = Who.FloorPoint(), Side = (Up^(Eye-Feet)).GetSafeNormal();
		FCollisionQueryParams Query(SCENE_QUERY_STAT(ChaseShot), true, &Who);
		if (World->OverlapBlockingTestByChannel(Eye, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(28.f), Query)) { return -6.; }
		double Count = 0.;
		if (const USkeletalMeshComponent* Body = bByBody ? Who.BodyMesh() : nullptr; Body && Body->DoesSocketExist(TEXT("spine_04")))
		{
			for (const TCHAR* Bone : {TEXT("head"), TEXT("spine_04"), TEXT("pelvis"), TEXT("calf_l")})
			{
				if (Open(*World, Eye, Body->GetSocketLocation(FName(Bone)), &Who)) { Count += 1.; }
			}
			return Count;
		}
		for (const FVector& Point : {Feet+Up*158., Feet+Up*112.+Side*20., Feet+Up*112.-Side*20., Feet+Up*50.})
		{
			if (Open(*World, Eye, Point, &Who)) { Count += 1.; }
		}
		return Count;
	}

	const ASpaceNpc* Subject = nullptr;
	FVector Offset = FVector::ZeroVector, Middle = FVector::ZeroVector, StandsAt = FVector::ZeroVector;
	double Hidden = 0., Since = 0., Turned = 0., Turns = 0., Lower = 0.;
	bool bHadBoth = false;
	TArray<FVeil> Kept; // round the place where it stands
};
