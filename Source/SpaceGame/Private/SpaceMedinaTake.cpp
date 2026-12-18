#include "SpaceMedinaTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceCounterVisit.h"
#include "SpaceSite.h"

bool FSpaceMedinaTake::Begin(const int32 Scenario, ASpaceSite& Town, FVector& OutEntry, FVector& OutFacing, FString& Note)
{
	struct FVisit { const TCHAR* Marker; const TCHAR* Unit; double Yaw = 0.; double Pitch = 0.; };
	static const FVisit Visits[] = {
		{TEXT("medina_tea_room"), TEXT("medina_house_02106"), 1., -9.},
		{TEXT("medina_spice_shop"), TEXT("medina_house_01991"), -9., -4.},
		{TEXT("medina_home"), TEXT("medina_house_24197"), -69., -11.},
		{TEXT("medina_clinic"), TEXT("medina_house_02222"), -66., -8.},
		{TEXT("medina_noodle_bar"), TEXT("medina_house_02142"), 56., -13.},
		{TEXT("medina_book_shop"), TEXT("medina_house_02293"), -7., -7.},
		{TEXT("medina_water_trade"), TEXT("medina_house_02035"), 3., -5.},
		{TEXT("medina_hostel_lobby"), TEXT("medina_house_24172"), -40., -11.},
		{TEXT("medina_repair_workshop"), TEXT("medina_house_22300"), -4., -4.},
		{TEXT("medina_domed_tea_house"), TEXT("medina_cantina_02068"), 0., -3.},
		{TEXT("medina_upper_landing"), TEXT("medina_cantina_02068")},
	};
	static_assert(UE_ARRAY_COUNT(Visits) == Last - First + 1);
	static const FVisit Gallery[] = {
		{TEXT("medina_high_stair"), TEXT("medina_gallery_02740")},
		{TEXT("medina_high_street"), TEXT("medina_gallery_02740")},
		{TEXT("medina_high_bridge"), TEXT("medina_gallery_03029")},
		{TEXT("medina_high_shop"), TEXT("medina_gallery_02687")},
	};
	static_assert(UE_ARRAY_COUNT(Gallery) == LastGallery - FirstGallery + 1);
	if (!IsScenario(Scenario)) { return false; }
	bService = IsService(Scenario);
	if (bService) { return Service.Begin(Scenario,Town,OutEntry,OutFacing,Note); }
	const bool bGallery = Scenario >= FirstGallery;
	const FVisit& Stop = bGallery ? Gallery[Scenario - FirstGallery] : Visits[Scenario - First];
	Note = Stop.Marker;
	bMoved = false;
	bArrived = false;
	Site = &Town;
	Building = Stop.Unit;
	bUpperFloor = Scenario == Last;
	if (!Town.CityInteriors().FindBuildingById(Building) || !Town.PlayerSpot(Note, Goal, OutFacing))
	{
		Note += TEXT(" missing building or destination");
		return false;
	}
	Waypoints.Reset();
	NextPoint = 0;
	NextProbe = 0.;
	LastLeg = INDEX_NONE;
	PeakHeightCm = WorstDropCm = StartTime = 0.;
	LookYawRad = FMath::DegreesToRadians(Stop.Yaw);
	LookPitchRad = FMath::DegreesToRadians(Stop.Pitch);
	if (bGallery)
	{
		Entry = Goal;
		Heading = OutFacing.GetSafeNormal();
		if (Scenario == 98)
		{
			// Walk over the last riser and turn onto the landing.
			// These targets are read-only. All movement uses normal input.
			Waypoints.Add(Town.ToWorld(FVector(-9.360, 184.402, 17.527)));
			Waypoints.Add(Town.ToWorld(FVector(-8.055, 185.701, 17.528)));
			FVector Direction;
			if (!Town.PlayerSpot(TEXT("medina_high_street"), Goal, Direction)) { return false; }
		}
		else if (Scenario == 99)
		{
			Goal = Entry + Heading * 965. + Town.GetActorUpVector() * 3.;
			LookYawRad = FMath::DegreesToRadians(23.);
		}
		else if (Scenario == 100)
		{
			Goal = Town.ToWorld(FVector(50.200, 192.929, 17.480));
			LookYawRad = FMath::DegreesToRadians(177.);
		}
		else
		{
			Goal = Entry + Heading * 287.;
			LookYawRad = FMath::DegreesToRadians(67.);
		}
		Waypoints.Add(Goal);
		OutEntry = Entry;
		Town.UpdateCityInteriorStreaming(Entry);
		return !Heading.IsNearlyZero();
	}
	if (bUpperFloor) { Entry = Goal; }
	else if (!Town.PlayerSpot(Note + TEXT("_entry"), Entry, OutFacing))
	{
		Note += TEXT(" missing street entrance");
		return false;
	}
	Heading = bUpperFloor ? OutFacing : FVector::VectorPlaneProject(Goal-Entry, Town.GetActorUpVector()).GetSafeNormal();
	OutFacing = Heading;
	OutEntry = Entry;
	Town.UpdateCityInteriorStreaming(Entry);
	return !Heading.IsNearlyZero();
}

void FSpaceMedinaTake::Walk(ASpaceCharacter& Walker, const double Time, const FString& Shots, const double DeltaSeconds)
{
	if (bService) { Service.Step(Walker,Shots,DeltaSeconds); return; }
	ASpaceCharacter::FCommands Input;
	if (!Waypoints.IsEmpty())
	{
		const ASpaceSite* Town = Site.Get();
		if (!Town) { Walker.Script = Input; return; }
		// Auto QA restarts its clock when the measurement interval opens.
		const double Now = Walker.GetWorld()->GetTimeSeconds();
		if (StartTime == 0.) { StartTime = Now; }
		if (Now - StartTime > .75)
		{
			const FVector Up = Town->GetActorUpVector();
			const FVector Foot = Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			const double Height = FVector::DotProduct(Foot - Entry, Up);
			PeakHeightCm = FMath::Max(PeakHeightCm, Height);
			WorstDropCm = FMath::Max(WorstDropCm, PeakHeightCm - Height);
			const FVector Ahead = FVector::VectorPlaneProject(Walker.LookDirection(), Up).GetSafeNormal();
			const FVector Right = FVector::CrossProduct(Up, Ahead);
			if (Waypoints.IsValidIndex(NextPoint))
			{
				const FVector Delta = FVector::VectorPlaneProject(Waypoints[NextPoint] - Foot, Up);
				if (Delta.Size() < 12.)
				{
					++NextPoint;
				}
				else
				{
					const FVector Drive = Delta.GetSafeNormal() * FMath::Clamp(Delta.Size() / 48., .32, 1.);
					Input.bWalk = true;
					Input.Forward = FVector::DotProduct(Drive, Ahead);
					Input.Right = FVector::DotProduct(Drive, Right);
					if (Waypoints.Num() > 1 && NextPoint > 0)
					{
						// Look into the turn, as a player would. Do not move the camera
						// past an obstruction if the character is still on the landing.
						const double Error = FMath::Atan2(Input.Right, Input.Forward);
						const double Limit = 2.45 * Walker.GetWorld()->GetDeltaSeconds();
						Input.YawRad = FMath::Clamp(Error, -Limit, Limit);
					}
					bMoved = true;
				}
			}
			else
			{
				// Turn back towards the crossing or into the trading room.
				const FVector Target = FQuat(Up, LookYawRad).RotateVector(Heading);
				const double Error = FMath::Atan2(FVector::DotProduct(Target, Right), FVector::DotProduct(Target, Ahead));
				const double Limit = 2.45 * Walker.GetWorld()->GetDeltaSeconds();
				Input.YawRad = FMath::Clamp(Error, -Limit, Limit);
			}
			static const bool bProbe = FParse::Param(FCommandLine::Get(), TEXT("TraceMedinaSteps"));
			if (bProbe && Waypoints.Num()>1 && (Now>=NextProbe || LastLeg!=NextPoint))
			{
				NextProbe = Now+.08;
				LastLeg = NextPoint;
				const UCharacterMovementComponent* Move = Walker.GetCharacterMovement();
				const FHitResult& Surface = Move->CurrentFloor.HitResult;
				const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Surface.GetComponent());
				const FVector Axis = FVector::CrossProduct(Up, Heading);
				const FVector D = Foot-Entry;
				const FVector V = Walker.GetVelocity();
				const FVector Pending = Walker.GetPendingMovementInputVector();
				const FVector Target = Waypoints.IsValidIndex(NextPoint) ? Waypoints[NextPoint] : Goal;
				const double RemainingCm = FVector::VectorPlaneProject(Target-Foot,Up).Size();
				UE_LOG(LogTemp, Display, TEXT("[medina-steps] t=%.3f dt=%.4f leg=%d f=%.2f r=%.2f z=%.2f vf=%.1f vr=%.1f vz=%.1f look=%.1f input=%.2f/%.2f pending=%.2f/%.2f gap=%.1f falling=%d floor=%s[%d] n=%.2f"),
					Now-StartTime, DeltaSeconds, NextPoint, D.Dot(Heading), D.Dot(Axis), Height,
					V.Dot(Heading), V.Dot(Axis), V.Dot(Up),
					FMath::RadiansToDegrees(FMath::Atan2(Ahead.Dot(Axis), Ahead.Dot(Heading))),
					Input.Forward, Input.Right, Pending.Dot(Heading), Pending.Dot(Axis), RemainingCm,
					Move->IsFalling() ? 1 : 0, Mesh ? *GetNameSafe(Mesh->GetStaticMesh()) : *GetNameSafe(Surface.GetComponent()),
					Surface.Item, Surface.ImpactNormal.Dot(Up));
			}
		}
		Walker.Script = Input;
		return;
	}
	const double Remaining = FVector::DotProduct(Goal-Walker.GetActorLocation(), Heading);
	// Keep aiming straight through a blocked doorway so the obstruction
	// remains in the capture. Once across the threshold, look at the room's
	// occupied area via ordinary mouse input. Never steer toward a wall if
	// the AutoQA sample clock has restarted after arrival.
	if (bMoved && Remaining <= 6.) { bArrived = true; }
	if (Time > .75 && !bUpperFloor && !bArrived && Remaining > 6.)
	{
		Input.bWalk = true;
		Input.Forward = FMath::Clamp(Remaining / 68., .22, 1.);
		bMoved = true;
	}
	else if (bArrived)
	{
		if (const ASpaceSite* Town = Site.Get())
		{
			const FVector Up = Town->GetActorUpVector();
			const FVector Target = FQuat(Up, LookYawRad).RotateVector(Heading);
			const FVector View = Walker.LookDirection();
			const FVector Ahead = FVector::VectorPlaneProject(View, Up).GetSafeNormal();
			const FVector Right = FVector::CrossProduct(Up, Ahead);
			const double Yaw = FMath::Atan2(FVector::DotProduct(Target, Right), FVector::DotProduct(Target, Ahead));
			const double Pitch = FMath::Asin(FMath::Clamp(FVector::DotProduct(View, Up), -1., 1.));
			const double Limit = 1.72 * Walker.GetWorld()->GetDeltaSeconds();
			Input.YawRad = FMath::Clamp(Yaw, -Limit, Limit);
			Input.PitchRad = FMath::Clamp(LookPitchRad - Pitch, -Limit, Limit);
		}
	}
	Walker.Script = Input;
}

bool FSpaceMedinaTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	if (bService) { return Service.Finish(Walker,Note); }
	Walker.Script = ASpaceCharacter::FCommands();
	const ASpaceSite* Town = Site.Get();
	if (!Town) { return false; }
	bool bLive = false;
	const auto& Units = Town->CityInteriors().Buildings;
	for (const int32 Index : Town->CityInteriorStreamerState().ActiveIndices())
	{
		if (Units.IsValidIndex(Index) && Units[Index].BuildingId == Building)
		{
			bLive = true;
			break;
		}
	}
	const FVector Up = Town->GetActorUpVector();
	const FVector Foot = Walker.GetActorLocation()-Up*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const double Ground = FVector::DotProduct(Foot-Goal, Up);
	const double Remaining = FVector::VectorPlaneProject(Foot-Goal, Up).Size();
	const double Travel = FVector::DotProduct(Foot-Entry,Heading);
	const bool bCrossed = bUpperFloor || (bMoved && Travel > 105.);
	Note += FString::Printf(TEXT(" / %s live %d, travelled %.2f m, target error %.0f cm, height %+.0f cm, %d active"),
		*Building, bLive, Travel*.01, Remaining, Ground, Town->ActiveStreamedBuildingCount());
	FHitResult Hit;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(MedinaDoorProbe), true, &Walker);
	const FVector From = Walker.InteractionHeadCm();
	bool bFaceClear = true;
	if (Walker.GetWorld()->LineTraceSingleByChannel(Hit, From, From + Walker.InteractionAim() * 1200., ECC_Visibility, Params))
	{
		const UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
		const FString Subject = Part ? GetNameSafe(Part->GetStaticMesh()) : GetNameSafe(Hit.GetActor());
		Note += FString::Printf(TEXT(", sightline %.0f cm to %s[%d]"), Hit.Distance, *Subject, Hit.Item);
		bFaceClear = Hit.Distance > 38. && !Subject.Contains(TEXT("foundation_skirt"));
	}
	if (!Walker.FocusPrompt().IsEmpty()) { Note += TEXT(", focus ") + Walker.FocusPrompt(); }
	if (!bUpperFloor && Building == TEXT("medina_cantina_02068"))
	{
		bLive &= SpaceCounterVisit::Validate(*Town, Walker, TEXT("bartender"),
			Town->ToWorld(FVector(-232.661, .131, 8.417)), Note);
	}
	if (!Waypoints.IsEmpty())
	{
		Note += FString::Printf(TEXT(", route %d/%d, peak rise %.2f m, largest drop %.2f m"),
			NextPoint, Waypoints.Num(), PeakHeightCm * .01, WorstDropCm * .01);
		if (Waypoints.IsValidIndex(NextPoint))
		{
			// A forward-facing sightline can miss a rail at shin level or
			// another pedestrian on a turn. Probe the same collision channel
			// as the walker, following the unfinished leg. Keep the take failed.
			const FVector FromCm = Walker.GetActorLocation();
			const FVector Leg = FVector::VectorPlaneProject(Waypoints[NextPoint]-Foot, Up);
			const UCapsuleComponent* Body = Walker.GetCapsuleComponent();
			const FCollisionShape Shape = FCollisionShape::MakeCapsule(
				Body->GetScaledCapsuleRadius(), Body->GetScaledCapsuleHalfHeight()-2.f);
			Note += FString::Printf(TEXT(", stalled %.1fs speed %.0f cm/s, leg error %.0f cm"),
				Walker.GetWorld()->GetTimeSeconds() - StartTime, Walker.GetVelocity().Size(), Leg.Size());
			FHitResult Stop;
			if (Walker.GetWorld()->SweepSingleByChannel(Stop, FromCm, FromCm+Leg, Body->GetComponentQuat(),
				ECC_Pawn, Shape, FCollisionQueryParams(SCENE_QUERY_STAT(MedinaLegProbe), false, &Walker)))
			{
				const UStaticMeshComponent* Solid = Cast<UStaticMeshComponent>(Stop.GetComponent());
				const FString Block = Solid ? GetNameSafe(Solid->GetStaticMesh()) : GetNameSafe(Stop.GetActor());
				Note += FString::Printf(TEXT(", leg blocked at %.0f cm by %s[%d] %+.0f cm high"),
					Stop.Distance, *Block, Stop.Item, FVector::DotProduct(Stop.ImpactPoint-Foot, Up));
			}
			else { Note += TEXT(", remaining leg clear"); }
			return false;
		}
		if (WorstDropCm > 48.) { return false; }
	}
	return bLive && bFaceClear && bCrossed && Remaining < 46. && FMath::Abs(Ground) < 32. && !Walker.GetCharacterMovement()->IsFalling();
}
