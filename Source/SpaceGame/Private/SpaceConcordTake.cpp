#include "SpaceConcordTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace ConcordTake
{
	// A present flag or a staged report is insufficient. Check each registered
	// structural mesh, its mounting and its player collision on the live site.
	static bool InspectCourt(const ASpaceSite* Site, FString& Note)
	{
		if (!IsValid(Site)) { return false; }
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site->GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		const FVector Seat = Site->ToWorld(FVector(32.32, 343.28, 3.5));
		int32 Solids = 0, Plants = 0, Clusters = 0, Slots = 0;
		TSet<FString> Seen;
		for (const auto* Batch : Batches)
		{
			if (!IsValid(Batch)) { continue; }
			const UStaticMesh* Asset = Batch->GetStaticMesh();
			if (!Asset || !Asset->GetName().StartsWith(TEXT("SM_cp36_"))) { continue; }
			const FString Name = Asset->GetName();
			if (Seen.Contains(Name) || !Batch->IsVisible() || !Batch->IsRegistered() || Batch->GetNumMaterials() == 0
				|| Asset->GetPathName() != TEXT("/Game/Art/Modular/MeridianCivic/") + Name + TEXT(".") + Name)
			{
				continue;
			}
			Seen.Add(Name);
			bool bShaded = true;
			for (int32 Slot = 0; Slot < Batch->GetNumMaterials(); ++Slot)
			{
				if (Batch->GetMaterial(Slot)) { ++Slots; }
				else { bShaded = false; }
			}
			if (!bShaded) { continue; }
			if (Name.StartsWith(TEXT("SM_cp36_plant_")))
			{
				if (Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision)
				{
					++Plants;
					Clusters += Batch->GetInstanceCount();
				}
				continue;
			}
			FTransform Placement;
			if (Batch->GetInstanceCount() == 1 && Batch->GetInstanceTransform(0, Placement, true)
				&& !Placement.ContainsNaN() && FVector::Dist(Placement.GetLocation(), Seat) < 1.
				&& Placement.GetScale3D().Equals(FVector::OneVector, .001)
				&& Placement.GetRotation().Equals(Site->GetActorQuat(), .0001)
				&& Batch->IsQueryCollisionEnabled()
				&& Batch->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block)
			{
				++Solids;
			}
		}
		Note += FString::Printf(TEXT(" solids=%d plants=%d clusters=%d slots=%d"), Solids, Plants, Clusters, Slots);
		return Seen.Num() == 13 && Solids == 9 && Plants == 4 && Clusters == 186;
	}

	static FVector Feet(const ASpaceCharacter& Walker, const FVector& Up)
	{
		return Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

bool FSpaceConcordTake::Begin(int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note)
{
	*this = FSpaceConcordTake();
	Id = Scenario;
	Up = City.GetActorUpVector();
	if (IsCourt(Id))
	{
		if (City.SiteName() != TEXT("meridian_next_v2") || !FParse::Param(FCommandLine::Get(), TEXT("MeridianCivic")))
		{
			Note = TEXT("Requires -MeridianNext -MeridianCivic");
			return false;
		}
		CivicSite = &City;
		const auto Waypoint = [this, &City](double X, double Y, double Z, double Wait = 0.,
			double TX = 0., double TY = 0., double TZ = 0., const TCHAR* Name = TEXT(""))
		{
			auto& P = Path.AddDefaulted_GetRef();
			P.At = City.ToWorld(FVector(32.32 + X, 343.28 + Y, 3.5 + Z));
			P.View = City.ToWorld(FVector(32.32 + TX, 343.28 + TY, 3.5 + TZ));
			P.Wait = Wait;
			P.Photo = Name;
		};
		switch (Id)
		{
		case 426:
			Note = TEXT("Waterfront stairs / orrery to the pool terraces");
			Waypoint(0., -66.662, .182, 2.3, 0., -17., 16., TEXT("civic_426_prom.png"));
			Waypoint(0., -63.75, .182);
			Waypoint(0., -55.76, 2.212);
			Waypoint(0., -50.58, 2.19, 1.78, 0., -34., 9.1, TEXT("civic_426_armilla.png"));
			Waypoint(11.601, -48., 2.19);
			Waypoint(11.601, -36., 2.19, 1.83, 37.1, -14.9, 8.83, TEXT("civic_426_pool.png"));
			Waypoint(11.601, -25.258, 2.19);
			Waypoint(0., -25.258, 2.19, 2.24, .0, 4., 12.4);
			break;
		case 427:
			Note = TEXT("The two flights / through the civil portico");
			Waypoint(0., -25.258, 2.19, 1.42, .0, 4., 12.4);
			Waypoint(0., -23.67, 2.19);
			Waypoint(0., -16.64, 4.051);
			Waypoint(0., -15.457, 4.043, 2.03, 1.9, .0, 16.48, TEXT("civic_427_eaves.png"));
			Waypoint(0., -14.424, 4.046);
			Waypoint(0., -7.43, 6.185);
			Waypoint(0., -3.5, 6.174, 2.43, .0, 16., 11.);
			break;
		case 428:
			Note = TEXT("The chamber / compass, gallery and dais");
			Waypoint(0., -3.5, 6.174, 1.63, .0, 16., 11.);
			Waypoint(0., .1, 6.14);
			Waypoint(0., 7.7, 6.14);
			Waypoint(0., 9.61, 6.30, 1.65, 0., 29., 11., TEXT("civic_428_gavel.png"));
			Waypoint(0., 12.287, 6.30, 1.83, 0., 16.23, 15.171, TEXT("civic_428_lantern.png"));
			Waypoint(0., 16.984, 6.30, 1.44, 13.1, 14.196, 9.43, TEXT("civic_428_seats.png"));
			Waypoint(0., 19.096, 6.299);
			Waypoint(0., 22.42, 7.643);
			Waypoint(0., 24.081, 7.60, 2.15, -.776, 5.097, 10.696);
			break;
		case 429:
			Note = TEXT("West stair / returning under the wing to the public garden");
			Waypoint(-78.31, -36.2, .141, 2.25, -61.1, -26.412, 7.71, TEXT("civic_429_arrival.png"));
			Waypoint(-75.94, -36.2, .141);
			Waypoint(-68.616, -36.2, 2.036);
			Waypoint(-68.266, -36.2, 2.0, 1.74, -64.154, -13., 9.368, TEXT("civic_429_wisteria.png"));
			Waypoint(-68.266, -19.47, 2.0);
			Waypoint(-68.266, -6.137, 2.0);
			Waypoint(-68.266, 21.551, 2.0);
			Waypoint(-69.946, 21.551, 2.017);
			Waypoint(-69.946, 29.3, 2.027, 1.74, -50., 31., 9.66, TEXT("civic_429_stairs.png"));
			Waypoint(-69.308, 29.3, 2.026);
			Waypoint(-64.762, 29.3, 4.051);
			Waypoint(-63.773, 29.3, 4.);
			Waypoint(-58.667, 29.3, 6.033);
			Waypoint(-57.387, 29.3, 6.061, 2.31, -37., 30., 9.476);
			break;
		default: return false;
		}
		Start = Path[0].At;
		Facing = (Path[0].View - Start - Up * 159.).GetSafeNormal();
		LastPosition = Start;
		return true;
	}
	FVector Forum, News, Landing, Bar, Unused;
	if (!City.PlayerSpot(TEXT("concord_forum"), Forum, Unused) || !City.PlayerSpot(TEXT("concord_news"), News, Unused)
		|| !City.PlayerSpot(TEXT("concord_landing"), Landing, Unused) || !City.PlayerSpot(TEXT("concord_sundial"), Bar, Unused))
	{
		Note = TEXT("Requires -MeridianNext and the Concord kit");
		return false;
	}
	auto At = [&City](double X, double Y, double Z = 9.696) { return City.ToWorld(FVector(X,Y,Z)); };
	const FVector Dial = At(32.32,379.61,16.382);
	auto Via = [this](const FVector& Floor)
	{
		Path.AddDefaulted_GetRef().At = Floor;
	};
	auto Pause = [this](const FVector& Floor, const FVector& Look, double Duration, const TCHAR* Name = TEXT(""))
	{
		auto& P = Path.AddDefaulted_GetRef();
		P.At = Floor;
		P.View = Look;
		P.Wait = Duration;
		P.Photo = Name;
	};
	if (Id == 140)
	{
		Note = TEXT("Capitol Station / news desk to Atlas Walk");
		Start = At(18.399,442.487,7.51);
		Pause(Start, At(18.32,394.71,11.97), 1.51, TEXT("atlas_140_exit.png"));
		Via(At(18.635,437.341,7.476));
		Via(At(18.411,430.345,5.14));
		Via(Forum);
		Via(At(15.6932,428.9751,5.14));
		Counter = At(10.2813,431.9125,5.14);
		CounterLeg = Path.Num();
		Pause(News, Counter + Up * 145., 2.38, TEXT("atlas_140_editions.png"));
		Via(At(15.6932,428.9751,5.14));
		Pause(Forum, At(18.32,394.,15.92), 1.17, TEXT("atlas_140_steps.png"));
		Via(At(18.32,424.46,5.14));
		Via(At(18.32,421.319,6.6587));
		Via(At(18.32,419.949,6.6587));
		Via(At(18.32,416.808,8.1773));
		Via(At(18.32,415.438,8.1773));
		Via(At(18.32,412.297));
		Pause(At(18.32,401.67), At(26.156,379.533,14.516), .938, TEXT("atlas_140_span.png"));
		Via(At(18.32,388.));
		Pause(Landing, Dial, 2.16);
	}
	else
	{
		Note = TEXT("Atlas Walk / Helion orrery to the Sundial counter");
		Start = Landing;
		// Read the inscription obliquely on arrival. Draw back toward the
		// parapet for the raised planets and the names around the sun.
		Pause(Start, At(30.768,379.901,15.828), 1.37, TEXT("atlas_141_terrace.png"));
		Via(At(24.236,385.564));
		Via(At(27.851,386.016));
		Pause(At(31.928,386.422), At(32.32,379.901,18.108), 1.72, TEXT("atlas_141_helion.png"));
		Via(At(37.053,384.808));
		Via(At(41.564,385.201));
		Via(At(43.663,385.503));
		Pause(At(45.707,385.553), At(46.88,381.532,11.329), 1.227, TEXT("atlas_141_bar.png"));
		Counter = At(46.88,381.532);
		CounterLeg = Path.Num();
		Pause(Bar, Counter + Up * 148., 3.25);
	}
	Facing = (Path[0].View - Start - Up * 159.).GetSafeNormal();
	LastPosition = Start;
	return true;
}

void FSpaceConcordTake::Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt)
{
	ASpaceCharacter::FCommands Input;
	if (!Path.IsValidIndex(Leg)) { Walker.Script = Input; return; }
	const auto& Mark = Path[Leg];
	const FVector Eye = Walker.InteractionHeadCm(), View = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(View, Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up, Ahead);
	const FVector Foot = ConcordTake::Feet(Walker, Up);
	const FVector Delta = FVector::VectorPlaneProject(Mark.At - Foot, Up);
	const FVector Previous = Leg > 0 ? Path[Leg-1].At : Mark.At;
	const FVector Flat = FVector::VectorPlaneProject(Mark.At - Previous, Up);
	const double Alpha = FMath::Clamp(FVector::DotProduct(Foot - Previous, Flat) / FMath::Max(1., Flat.SizeSquared()), 0., 1.);
	const double Offset = FVector::DotProduct(Foot - (Previous + Alpha * (Mark.At-Previous)), Up);
	WorstFloor = FMath::Max(WorstFloor, FMath::Abs(Offset));
	const double Rise = FVector::DotProduct(Foot - Path[0].At, Up);
	MinHeight = FMath::Min(MinHeight, Rise);
	MaxHeight = FMath::Max(MaxHeight, Rise);
	Travel += FVector::VectorPlaneProject(Foot - LastPosition, Up).Size();
	LastPosition = Foot;
	const bool bPause = Mark.Wait > 0.;
	bArrived |= Delta.Size() < (bPause ? 11. : 18.);
	FVector Target = View;
	if (!bArrived)
	{
		const FVector Direction = Delta.GetSafeNormal();
		const double Speed = FMath::Clamp(Delta.Size() / (bPause ? 63. : 35.), .205, 1.);
		Input.bWalk = true;
		Input.Forward = FVector::DotProduct(Direction, Ahead) * Speed;
		Input.Right = FVector::DotProduct(Direction, Right) * Speed;
		const double Slope = FVector::DotProduct(Mark.At-Previous, Up) / FMath::Max(1., Flat.Size());
		Target = (Direction + Up * (Slope * .439 + (Id == 140 && Leg >= 8 ? .089 : -.046))).GetSafeNormal();
	}
	if (bPause && (bArrived || Delta.Size() < 142.))
	{
		Target = (Mark.View-Eye).GetSafeNormal();
	}
	if (bArrived && bPause && FVector::DotProduct(View, Target) > .99)
	{
		AtMark += Dt;
		if (Leg == CounterLeg)
		{
			const auto* Actor = Cast<ASpaceNpc>(Walker.FocusTarget());
			if (IsValid(Actor) && Actor->Trade() == (Id == 140 ? TEXT("trader") : TEXT("bartender"))
				&& FVector::Dist(Actor->FloorPoint(), Counter) < 83.)
			{
				bContact = true;
				TimeAtCounter += Dt;
			}
		}
		if (!Mark.Photo.IsEmpty() && Shutter != Leg && AtMark > Mark.Wait * .644 && !FScreenshotRequest::IsScreenshotRequested())
		{
			IFileManager::Get().MakeDirectory(*Directory, true);
			FScreenshotRequest::RequestScreenshot(Directory / Mark.Photo, false, false);
			Shutter = Leg;
		}
	}
	if (bArrived && AtMark >= Mark.Wait)
	{
		++Leg;
		bArrived = false;
		AtMark = 0.;
	}
	const double Limit = 2.326 * Dt;
	const auto Pitch = [this](const FVector& V) { return FMath::Asin(FMath::Clamp(FVector::DotProduct(V, Up), -1., 1.)); };
	Input.YawRad = FMath::Clamp(FMath::Atan2(FVector::DotProduct(Target, Right), FVector::DotProduct(Target, Ahead)), -Limit, Limit);
	Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(View), -Limit, Limit);
	Walker.Script = Input;
}

bool FSpaceConcordTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	Walker.Script = ASpaceCharacter::FCommands();
	if (Path.IsEmpty()) { return false; }
	const FVector D = ConcordTake::Feet(Walker, Up) - Path.Last().At;
	const double Error = FVector::VectorPlaneProject(D, Up).Size();
	const double Height = FVector::DotProduct(D, Up);
	const bool bArrivedAtEnd = Finished() && Error < 38. && FMath::Abs(Height) < 21.
		&& !Walker.GetCharacterMovement()->IsFalling() && WorstFloor < 32.;
	if (IsCourt(Id))
	{
		static constexpr double MinimumWalk[] = { 6125., 2090., 2670., 8670. };
		static constexpr double MinimumClimb[] = { 187., 386., 134., 576. };
		const int32 Index = Id - 426;
		const FVector Look = (Path.Last().View - Walker.InteractionHeadCm()).GetSafeNormal();
		const double Facing = FVector::DotProduct(Walker.LookDirection().GetSafeNormal(), Look);
		const bool bCourt = ConcordTake::InspectCourt(CivicSite.Get(), Note);
		const bool bPassed = bCourt && bArrivedAtEnd && Travel > MinimumWalk[Index]
			&& MaxHeight - MinHeight > MinimumClimb[Index] && Facing > .985;
		Note += FString::Printf(TEXT(" civic_court=%d walked=%d/%d XY=%.1fcm Z=%+.1fcm travel=%.2fm rise=%.2fm floor_error=%.1fcm look=%.3f"),
			bPassed, Leg, Path.Num(), Error, Height, Travel * .01, (MaxHeight-MinHeight) * .01, WorstFloor, Facing);
		return bPassed;
	}
	const bool bCounter = ASpaceNpc::AreNpcsDisabled() || (bContact && TimeAtCounter > .65);
	const bool bRoute = Id == 140 ? Travel > 6000. && MaxHeight - MinHeight > 431. : Travel > 2760.;
	Note += FString::Printf(TEXT(", walked=%d/%d %s=%d XY=%.0f cm Z=%+.0f cm travel=%.2fm relief=%.2fm floor_error=%.1fcm post=%d focus=%.2fs prompt=%s"),
		Leg, Path.Num(), Id == 140 ? TEXT("crossing") : TEXT("terrace"), bArrivedAtEnd && bRoute,
		Error, Height, Travel*.01, (MaxHeight-MinHeight)*.01, WorstFloor, bContact, TimeAtCounter, *Walker.FocusPrompt());
	return bArrivedAtEnd && bRoute && bCounter;
}

