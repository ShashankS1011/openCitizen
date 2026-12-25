#include "SpaceCarryTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "SpaceCarryLife.h"
#include "SpaceCarryYard.h"
#include "SpaceProps.h"
#include "SpaceCharacter.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyPose.h"
#include "SpaceDailyProps.h"
#include "SpaceDailySets.h"
#include "SpaceDailyStreet.h"
#include "SpaceReviewCamera.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

using SpaceCarry::ELoad;

namespace SpaceCarryTakes
{
	struct FCast { int32 Stage, Shot; const TCHAR* Role; ELoad Load; double Lane, From, To, HighFrom, HighTo; };
	// (Lane: towards the camera. From and To: along the picture. The heights are of what it stands on.)
	const FCast Casts[] = {
		{820, 0, TEXT("trader"), ELoad::Carton, 0., -290., 290., 0., 46.},
		{820, 1, TEXT("dockhand"), ELoad::Tote, 0., -290., 290., 14., 0.},
		{821, 0, TEXT("mechanic"), ELoad::Crate, 0., -230., 230., 14., 0.},
		{821, 1, TEXT("dockhand"), ELoad::Case, 0., -290., 290., 40., 0.},
		{822, 0, TEXT("worker"), ELoad::Sack, 0., -290., 290., 14., 40.},
		{822, 1, TEXT("colonist"), ELoad::Parcel, 0., -290., 290., 74., 0.},
		{823, 0, TEXT("dockhand"), ELoad::Crate, 60., -250., 210., 14., 0.},
		{823, 0, TEXT("mechanic"), ELoad::Tote, -90., 300., -290., 0., 46.},
		{823, 0, TEXT("worker"), ELoad::Sack, -240., -330., 330., 14., 14.},
		{823, 0, TEXT("trader"), ELoad::Carton, -380., 280., -330., 46., 0.},
		{825, 0, TEXT("dockhand"), ELoad::Pallet, 0., -190., 330., 0., 0.},
		{826, 0, TEXT("dockhand"), ELoad::Trunk, 0., -300., 300., 0., 0.},
		{826, 0, TEXT("mechanic"), ELoad::None, 140., -300., 300., 0., 0.},
		{829, 0, TEXT("mechanic"), ELoad::Kit, 0., -290., 290., 0., 78.},
		{829, 1, TEXT("dockhand"), ELoad::Tote, 0., -290., 290., 0., 95.},
		{830, 0, TEXT("worker"), ELoad::Tow, -60., -330., 330., 0., 0.},
	};
	// Where the lens may stand for a yard, against its middle.
	const FVector Views[] = {{-430., 190., 168.}, {-430., -190., 168.}, {-300., 330., 175.}, {-300., -330., 175.}, {430., 190., 168.}, {430., -190., 168.}, {-250., 60., 215.}, {60., 560., 190.}, {60., -560., 190.}};
}
using namespace SpaceCarryTakes;

void FSpaceCarryTake::Begin(const int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front)
{
	End();
	*this = {};
	SpaceDailySets::Aloft(true);
	Stage = Id;
	FSpaceCarryYards::bAtOnce = (Id == 824 && !Day()) || Id == 828;
	const FVector Up = Site.GetActorUpVector();
	Base = FTransform(FRotationMatrix::MakeFromXZ(Front, Up).ToQuat(), Floor);
	Csv = TEXT("time,who,step,phase,up,short_l,short_r,load_x,load_y,load_z,hip_z,lx,ly,lz,rx,ry,rz,speed\n");
	UWorld* World = Site.GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	for (int32 I = 0; I < UE_ARRAY_COUNT(Casts); ++I)
	{
		const FCast& Cast = Casts[I];
		if (Cast.Stage != Id) { continue; }
		FHand& One = Hands.AddDefaulted_GetRef();
		One.Cast = I;
		const double Way = FMath::Sign(Cast.To-Cast.From);
		const FVector At = Base.TransformPosition(FVector(Cast.Lane+(Id == 826 && Cast.Load == ELoad::Trunk ? -110. : 0.), Cast.From+Way*(Id == 826 ? -190. : Id == 825 ? -210. : 210.), 0.)), Face = Base.TransformVectorNoScale(FVector(0., Id == 825 || Id == 826 || Id == 830 ? Way : -Way, 0.));
		ASpaceNpc* Person = World->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(), At, Face.Rotation(), Params);
		if (!Person) { continue; }
		Person->SetActorTickEnabled(false);
		Person->Site = &Site;
		const uint32 Seed = 9173u+static_cast<uint32>(Id)*41u+static_cast<uint32>(I)*577u;
		Person->Stand(Cast.Role, Seed, At, Face, Up, Site.PlaceIndex(), true, Seed);
		Person->bSoftSteps = true;
		Person->BodyMesh()->RemoveTickPrerequisiteActor(Person);
		if (AGameModeBase* Director = World->GetAuthGameMode()) { Person->BodyMesh()->AddTickPrerequisiteActor(Director); }
		Person->SetNearFaceSlotIndex(Hands.Num()-1);
		Person->ReadyForCloseup(true);
		One.Who = Person;
		AActor* Set = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
		USceneComponent* Root = NewObject<USceneComponent>(Set);
		Root->SetMobility(EComponentMobility::Movable);
		Set->SetRootComponent(Root);
		Root->RegisterComponent();
		Root->SetWorldTransform(Base);
		One.Set = Set;
	}
}

void FSpaceCarryTake::End()
{
	FSpaceDailyLife::bHelmTaken = false;
	FSpaceCarryYards::bAtOnce = false;
	if (ASpaceCharacter* Player = Goer.Get()) { Player->SetActorEnableCollision(true); FSpaceDailyLife::bNobodyThere = false; }
	Goer = nullptr;
	for (FHand& One : Hands)
	{
		if (ASpaceNpc* Person = One.Who.Get()) { if (Person->Daily) { Person->Daily->Errand.Reset(); } Person->Destroy(); }
		if (AActor* Set = One.Set.Get()) { Set->Destroy(); }
	}
	Hands.Reset();
}

void FSpaceCarryTake::Send(FHand& One)
{
	const FCast& Cast = Casts[One.Cast];
	if (Cast.Load == ELoad::None) { return; }
	if (Cast.Load == ELoad::Tow)
	{
		// (They have it from the start: nobody ever sees it taken up.)
		if (One.Load.IsValid()) { One.Load->DestroyComponent(); }
		if (FSpaceCarryErrand::Haul(*One.Who, 0., .99)) { One.Load = FSpaceCarryErrand::Of(*One.Who)->Load(); }
		return;
	}
	if (Cast.Load == ELoad::Trunk)
	{
		// (From the left of the picture to the right: the first of the cast has the far end.)
		ASpaceNpc* Other = Hands.Last().Who.Get();
		if (!Other || One.Trips > 0) { return; }
		const FQuat Way = FRotationMatrix::MakeFromXZ(FVector(0., FMath::Sign(Cast.To-Cast.From), 0.), FVector::UpVector).ToQuat();
		const bool bFirstLeft = Way.RotateVector(FVector::RightVector).X > 0.;
		FSpaceCarryErrand::GiveTwo(bFirstLeft ? *One.Who : *Other, bFirstLeft ? *Other : *One.Who, One.Load.Get(), One.Set->GetRootComponent(), FTransform(Way, One.Ends[0].GetLocation()), FTransform(Way, One.Ends[1].GetLocation()), {});
		One.bDown = false;
		return;
	}
	const int32 From = One.bBack ? 1 : 0;
	// (Taken up from the side they come from, whichever end that is.)
	const auto Faced = [&](const int32 End)
	{
		const double Way = FMath::Sign(Cast.To-Cast.From)*(End || (Cast.Load == ELoad::Pallet && !One.bBack) ? 1. : -1.);
		return FTransform(FRotationMatrix::MakeFromXZ(FVector(0., Way, 0.), FVector::UpVector).ToQuat(), One.Ends[End].GetLocation());
	};
	One.bDown = false;
	FSpaceCarryErrand::Give(*One.Who, Cast.Load, One.Load.Get(), One.Set->GetRootComponent(), Faced(From), Faced(1-From), {},
		// (A pallet goes round in a wide curve, away from the lens, to come back.)
		Cast.Load == ELoad::Pallet && One.bBack ? TArray<FVector>{FVector(-190., 640., 0.), FVector(-400., 470., 0.), FVector(-330., 150., 0.)} : TArray<FVector>());
}

void FSpaceCarryTake::Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt, const double Duration)
{
	if (Stage == 824 && Day()) { StepDay(Site, Walker, Camera, Time, Dt); return; }
	if (Stage == 824 || Stage == 828) { StepYard(Site, Walker, Camera, Time, Dt); return; }
	const FVector Up = Base.GetUnitAxis(EAxis::Z);
	const bool bYard = Stage == 823 || (Stage >= 825 && Stage != 829);
	const double Half = FMath::Max(Duration, 1.)*(Stage == 822 ? .64 : .5);
	bool bFront = false; // (the sack goes over seen from the side and comes back seen from before)
	const int32 Shot = bYard || Time < Half ? 0 : 1;
	double Mid = 0.;
	for (FHand& One : Hands)
	{
		ASpaceNpc* Person = One.Who.Get();
		AActor* Set = One.Set.Get();
		if (!Person || !Set) { continue; }
		const FCast& Cast = Casts[One.Cast];
		const double Way = FMath::Sign(Cast.To-Cast.From);
		const bool bOn = Cast.Shot == Shot;
		Person->NearCm = 380.;
		const FVector Face = Base.TransformVectorNoScale(FVector(0., Stage == 825 || Stage == 826 || Stage == 830 ? Way : -Way, 0.));
		if (!One.bPlaced)
		{
			FVector Ground, Ends[2];
			const FVector At[2] = {Base.TransformPosition(FVector(Cast.Lane, Cast.From, 0.)), Base.TransformPosition(FVector(Cast.Lane, Cast.To, 0.))};
			if (!Person->FloorUnder(Person->FloorAt, Ground) || !Person->FloorUnder(At[0]+Up*20., Ends[0]) || !Person->FloorUnder(At[1]+Up*20., Ends[1])) { continue; }
			Person->Place(Ground, Face);
			One.bPlaced = true;
			const SpaceCarry::FLoad& Load = SpaceCarry::LoadOf(Cast.Load);
			for (int32 End = 0; End < 2; ++End)
			{
				const double High = End ? Cast.HighTo : Cast.HighFrom;
				const FVector Foot = Base.InverseTransformPosition(Ends[End]);
				One.Ends[End] = FTransform(FQuat::Identity, Foot+FVector(0., 0., High));
				if (High < 1.) { continue; }
				SpaceDailySets::Under(*Set, Set->GetRootComponent(), FTransform(FRotator(0., 90., 0.), Foot), Load.Deep+10., Load.Wide+16., High, static_cast<uint32>(One.Cast*2+End));
			}
			One.Load = SpaceDailyProps::MakeLoad(Cast.Load, *Set, Set->GetRootComponent(), 211u+static_cast<uint32>(One.Cast)*13u);
			if (One.Load.IsValid()) { One.Load->SetRelativeLocationAndRotation(One.Ends[0].GetLocation(), FRotationMatrix::MakeFromXZ(FVector(0., Cast.Load == ELoad::Pallet ? Way : -Way, 0.), FVector::UpVector).ToQuat()); }
		}
		if (!Person->HasAppearance() && Person->ReadyForCloseup(true)) { Person->BuildAppearance(); }
		Person->SetActorHiddenInGame(!bOn); Set->SetActorHiddenInGame(!bOn);
		if (!Person->HasAppearance()) { continue; }
		double Speed = 0.;
		FVector Look = Face;
		TSharedPtr<FSpaceCarryErrand> Job = FSpaceCarryErrand::Of(*Person);
		if (Time > 0. && bOn && (One.Load.IsValid() || Cast.Load == ELoad::None))
		{
			if (!Job || Job->Over())
			{
				if (One.bDown) { One.bDown = false; One.bBack = !One.bBack; ++Done; One.Rest = 1.6; }
				else if (One.Trips == 0 && One.Rest == 0.) { One.Rest = .35+(bYard ? .55*(One.Cast%4) : 0.); }
				Look = Person->Facing;
				One.Rest -= Dt;
				if (One.Rest <= 0. && (bYard || One.Trips < (Stage == 822 && Cast.Shot == 0 ? 2 : 1))) { Send(One); ++One.Trips; Job = FSpaceCarryErrand::Of(*Person); }
			}
			if (Job && Job->Hauling())
			{
				// Away along the picture, round, and back past the lens.
				const FVector Here = Base.InverseTransformPosition(Person->FloorAt);
				const double Turn = Time < 5. ? 0. : Time < 12. ? 26. : Time < 17. ? 0. : 30.;
				Look = Person->Facing.RotateAngleAxis(Turn*.35, Up);
				Speed = 94.*FMath::SmoothStep(.5, 1.6, Time);
				FVector Ground;
				if (FMath::Abs(Here.Y) < 900. && Person->FloorUnder(Person->FloorAt+Person->Facing*(Speed*Dt)+Up*20., Ground)) { Person->FloorAt = Ground; Person->MoveDir = Person->Facing; } else { Speed = 0.; }
			}
			else if (Job) { Job->Walk(*Person, Dt, Speed, Look); }
			if (Job && (Job->Step == FSpaceCarryErrand::EStep::Set || Cast.Load == ELoad::Trunk)) { One.bDown = true; }
			// (Let go of: there has to be something under it.)
			const bool bHas = Job && Job->Carrier().Now().bHas;
			if (One.bHad && !bHas && Job && Cast.Load != ELoad::Trunk && Cast.Load != ELoad::Pallet && Cast.Load != ELoad::Tow) { One.Feel = 2; }
			if (One.Feel > 0 && --One.Feel == 0) { SpaceDailySets::Check(*Person->GetWorld(), One.Load->GetComponentLocation(), Up, Person, FString::Printf(TEXT("%d: load %d"), Stage, One.Cast)); }
			One.bHad = bHas;
		}
		Person->Present(Dt, Speed, Speed > 0. ? Person->MoveDir : FVector::ZeroVector, Look, false);
		bFront |= bOn && Stage == 822 && One.bBack;
		if (bOn && (Stage != 826 || &One == &Hands[0])) { Mid = Base.InverseTransformPosition(Person->FloorAt).Y; }

		if (Time <= 0. || !Job || !bOn || !One.Load.IsValid()) { continue; }
		const FSpaceDailyLife* Life = FSpaceDailyLife::Of(*Person);
		if (!Life) { continue; }
		// Last frame's finished pose.
		const SpaceCarry::FWant& Want = Life->Shown().Carry;
		const auto Own = [&](const TCHAR* Bone) { return Base.InverseTransformPosition(Person->BodyMesh()->GetSocketLocation(Bone)); };
		const FVector L = Own(TEXT("ball_l")), R = Own(TEXT("ball_r")), Hip = Own(TEXT("pelvis")), Load = Base.InverseTransformPosition(One.Load->GetComponentLocation());
		const FVector Feet[2] = {L, R};
		const auto Phase = Job->Carrier().Phase();
		if (Phase == SpaceCarry::FCarrier::EPhase::Down || Phase == SpaceCarry::FCarrier::EPhase::Lift || Phase == SpaceCarry::FCarrier::EPhase::Lower)
		{
			for (int32 I = 0; I < 2; ++I) { if (!One.Foot[I].IsZero()) { Slid = FMath::Max(Slid, FVector::Dist2D(One.Foot[I], Feet[I])); } }
		}
		One.Foot[0] = L; One.Foot[1] = R;
		if (Want.bHas)
		{
			// (Only the hands that hold it: one may already be on its way down.)
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const int32 Of = Want.bMirrored ? 1-Side : Side;
				if (SpaceCarry::LoadOf(Want.Load).Keep[Of].In == SpaceDaily::EFrame::Hang) { continue; }
				const double Miss = Life->Shown().Short[Side];
				Short += Miss; ++Held; WorstShort = FMath::Max(WorstShort, Miss);
			}
		}
		WorstOff = FMath::Max(WorstOff, Job->SetOff);
		++Rows;
		Csv += FString::Printf(TEXT("%.3f,%d,%d,%d,%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.1f\n"), Time, One.Cast, static_cast<int32>(Job->Step), static_cast<int32>(Phase), Want.Up,
			Life->Shown().Short[0], Life->Shown().Short[1], Load.X, Load.Y, Load.Z, Hip.Z, L.X, L.Y, L.Z, R.X, R.Y, R.Z, Speed);
	}
	Eye = Time <= 0. ? Mid : FMath::FInterpTo(Eye, Mid, Dt, 2.6);
	if (!bYard && FMath::Abs(Eye-Mid) > 260.) { Eye = Mid; }
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, Along=Eye, bYard, bFront, bWith=Stage == 825 || Stage == 826 || Stage == 830](ACameraActor& Lens, ASpaceCharacter&)
	{
		// From the side and a little ahead, near enough for the hands.
		const FVector Pivot = bYard ? FVector(bWith ? -70. : -120., bWith ? FMath::Clamp(Along, -420., 420.) : 0., 70.) : FVector(0., Along, 84.), Off = bYard ? FVector(560., 90., 120.) : bFront ? FVector(105., -330., 40.) : FVector(345., 95., 48.);
		const FVector At = Frame.TransformPosition(Pivot+Off);
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Frame.TransformPosition(Pivot)-At, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(60.f);
	});
}

bool FSpaceCarryTake::Day()
{
	static const bool bDay = FParse::Param(FCommandLine::Get(), TEXT("CarryDay"));
	return bDay;
}

bool FSpaceCarryTake::StepRide(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const TArray<ASpaceNpc*>& People, const double Time, const double Dt)
{
	ASpaceGameMode* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	ASpaceShip* Ship = Game ? Game->PlayerShip() : nullptr;
	if (!Ship || Site.Pads().Num() < 2) { return false; }
	const auto Inside = [&](const ASpaceNpc& Who) { return Ship->IsInCabin(Who.Feet()+Who.GetActorUpVector()*20.); };
	RideFor += Dt;
	if (RidePhase == 0)
	{
		if (Time < 12.) { return false; }
		for (ASpaceNpc* Who : People) { if (Who && Inside(*Who) && Ship->ToShipM(Who->Feet()).X > Ship->Class().DoorM.X+1.2 && Ship->SetRamp(false, false)) { Rider = Who; RidePhase = 1; RideFor = 0.; break; } }
		if (RidePhase == 0) { return false; }
	}
	ASpaceNpc* Who = Rider.Get();
	if (!Who) { return true; }
	if (RidePhase == 1)
	{
		// (Out again before it was shut: the next time, then.)
		if (!Inside(*Who)) { Ship->SetRamp(true, false); RidePhase = 0; Aim = FVector::ZeroVector; return false; }
		if (Ship->IsRampShut() && RideFor > 1.) { Ship->ParkOnPad(Game->BodyAt(Ship->GetActorLocation()), Site.Pads().Last()); Ship->SnapParts(1., 0.); RidePhase = 2; RideFor = 0.; RideEye = FVector::ZeroVector; }
	}
	else if (RidePhase == 2)
	{
		bRode |= Who->OnFlightDeck();
		if (RideFor > 13. && Ship->SetRamp(true, false)) { RidePhase = 3; RideFor = 0.; }
	}
	else { bOffAgain |= !Who->OnFlightDeck() && !Inside(*Who); }
	// In her from whichever corner sees them; for the way off from the ground astern.
	const FVector Up = Ship->GetActorUpVector(), Head = Who->Feet()+Up*100.;
	const bool bOut = RidePhase == 3 && RideFor > 2.;
	if (RideEye.IsZero() && !bOut)
	{
		double Best = 0.;
		FCollisionQueryParams Query(FName(TEXT("CarryLens")), true, &Walker);
		Query.AddIgnoredActor(Who);
		for (int32 I = 0; I < 24; ++I)
		{
			const FVector Way = Ship->GetActorQuat().RotateVector(FRotator(12., 15.*I, 0.).Vector());
			FHitResult Hit;
			const double Far = FMath::Min(360., Site.GetWorld()->LineTraceSingleByChannel(Hit, Head, Head+Way*400., ECC_Visibility, Query) ? Hit.Distance-28. : 360.);
			if (Far > Best+6.) { Best = Far; RideEye = Ship->ToShipM(Head+Way*Far); }
		}
	}
	const FVector Eye = Ship->FromShipM(bOut ? Ship->Class().BoardM+FVector(-8.5, 5.6, 1.7) : RideEye);
	SpaceReviewCamera::Track(Camera, Walker, [Eye, Head, Up, bOut](ACameraActor& Lens, ASpaceCharacter&)
	{
		Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Head-Up*12.-Eye, Up).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(bOut ? 50.f : 74.f);
	});
	return true;
}

void FSpaceCarryTake::StepYard(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt)
{
	const FSpaceCarryYards* Yards = Site.Carrying();
	FTransform Where;
	TArray<ASpaceNpc*> People;
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	static const bool bRide = FParse::Param(FCommandLine::Get(), TEXT("RideAlong"));
	static const bool bSwap = FParse::Param(FCommandLine::Get(), TEXT("BerthSwap"));
	if (bSwap && Stage == 828) { StepSwap(Site, Walker, Camera, Time, Dt); return; }
	if (bRide && Stage == 828)
	{
		if (Yards) { Yards->Nearest(Base.GetLocation(), Where, People, true); }
		if (StepRide(Site, Walker, Camera, People, Time, Dt)) { return; }
		People.Reset();
	}
	if (!Yards || !Yards->Nearest(Base.GetLocation(), Where, People, Stage == 828) || People.IsEmpty()) { return; }
	if (Time <= 0.) { Before = Yards->Moved(); }
	Moved = Yards->Moved()-Before;
	Rows += Time > 0.;
	Held = People.Num();
	const FVector Now = Where.InverseTransformPosition(People[0]->Feet());
	if (Stage == 828)
	{
		// From the ground astern of her, and from the forward end of the hold while they are in it.
		const bool bWas = bInside;
		bInside = bInside ? Now.X > -760. : Now.X > -640.;
		// For the last of it somebody has taken her helm: everybody off, seen from outside.
		if (Time > 33. && !bRide)
		{
			FSpaceDailyLife::bHelmTaken = true; bInside = false;
			StillIn = 0;
			for (const ASpaceNpc* Who : People) { StillIn += Where.InverseTransformPosition(Who->Feet()).X > -900.; }
		}
		const FVector See = Now+FVector(bInside ? 0. : 40., bInside ? 20. : 0., bInside ? 88. : 98.);
		Aim = Aim.IsZero() || bWas != bInside ? See : FMath::VInterpTo(Aim, See, Dt, 2.4);
		// (Whichever corner of the hold sees them: from the one that was always taken a bulkhead stood in the way.)
		if (bInside)
		{
			FCollisionQueryParams Query(FName(TEXT("CarryLens")), true, &Walker);
			for (ASpaceNpc* Who : People) { Query.AddIgnoredActor(Who); }
			const auto Far = [&](const FVector& Way)
			{
				FHitResult Hit;
				const FVector From = Where.TransformPosition(See), To = Where.TransformPosition(See+Way);
				return Site.GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Query) ? FMath::Max(0., Hit.Distance-28.) : Way.Size();
			};
			Blind = bWas != bInside || Far(Corner-See) < (Corner-See).Size()-40. ? Blind+Dt : 0.;
			if (bWas != bInside || Corner.IsZero() || Blind > .5)
			{
				double Best = 0.;
				for (int32 I = 0; I < 24; ++I) { const FVector Way = FRotator(14., 15.*I, 0.).Vector()*380.; if (const double D = Far(Way); D > Best+6.) { Best = D; Corner = See+Way.GetSafeNormal()*D; } }
				Blind = 0.;
			}
		}
		SpaceReviewCamera::Track(Camera, Walker, [Where, Aim=Aim, Corner=Corner, bIn=bInside](ACameraActor& Lens, ASpaceCharacter&)
		{
			const FVector At = Where.TransformPosition(bIn ? Corner : FVector(-1705., 560., 22.));
			Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Where.TransformPosition(Aim)-At, Where.GetUnitAxis(EAxis::Z)).ToQuat());
			Lens.GetCameraComponent()->SetFieldOfView(bIn ? 74.f : 50.f);
		});
		return;
	}
	const FVector Want(0., FMath::Clamp(Now.Y, -330., 330.), 82.);
	Aim = Aim.IsZero() ? Want : FMath::VInterpTo(Aim, Want, Dt, 1.7);
	// Out of the pad, looking at them past the lane and a little along it: from the first side nothing stands in the way of.
	if (View == INDEX_NONE)
	{
		double Best = -1.;
		for (int32 I = 0; I < UE_ARRAY_COUNT(Views); ++I)
		{
			double Clear = 1.;
			FCollisionQueryParams Query(FName(TEXT("CarryLens")), true, &Walker);
			for (ASpaceNpc* Who : People) { Query.AddIgnoredActor(Who); }
			for (const double Y : {-220., 0., 220.})
			{
				FHitResult Hit;
				const FVector From = Where.TransformPosition(FVector(Views[I].X, Y*.55+Views[I].Y, Views[I].Z)), To = Where.TransformPosition(FVector(Views[I].X < 0. ? -45. : 45., Y, 95.));
				if (Site.GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Query)) { Clear -= .33*(1.-Hit.Time)+.05; }
			}
			if (Clear > Best+.02) { Best = Clear; View = I; }
		}
	}
	SpaceReviewCamera::Track(Camera, Walker, [Where, Aim=Aim, Off=Views[View]](ACameraActor& Lens, ASpaceCharacter&)
	{
		const FVector At = Where.TransformPosition(FVector(Off.X, Aim.Y*.55+Off.Y, Off.Z));
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Where.TransformPosition(Aim)-At, Where.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(62.f);
	});
}

void FSpaceCarryTake::StepSwap(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt)
{
	ASpaceGameMode* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	ASpaceShip* Ship = Game ? Game->PlayerShip() : nullptr;
	if (!Ship) { return; }
	static const TCHAR* Ships[] = {TEXT("wyvern_v7"), TEXT("halcyon_v7"), TEXT("shrike_v7"), TEXT("kestrel_v7")};
	const int32 Now = Time < 18. ? 0 : Time < 50. ? 1 : Time < 72. ? 2 : 3; // (the big one lies there long enough for people to come up to her)
	BerthedFor += Dt;
	if (Now != Berthed)
	{
		if (Ship->Class().Id != Ships[Now]) { Ship->SetClass(Ships[Now]); }
		Berthed = Now; BerthedFor = 0.; BerthEye = FVector::ZeroVector;
	}
	const FVector Up = Site.GetActorUpVector(), Half = Ship->Class().HullHalfM;
	if (Time > 0. && (BerthCount += Dt) >= 1.)
	{
		BerthCount = 0.; ++Rows;
		int32 In = 0, Near = 0;
		FString Who;
		for (AActor* Each : Site.Folk())
		{
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
			if (!Npc || Npc->IsHidden() || FVector::Dist(Npc->Feet(), Ship->GetActorLocation()) > Half.Size2D()*100.+900.) { continue; }
			++Near;
			// (Up her ramp and in her hold they are at work.)
			const FVector M = Ship->ToShipM(Npc->Feet());
			if (FSpaceDailyStreet::UnderShip(Ship, Npc->Feet(), true) && !(Ship->HasWyvernRefit() && M.X < 0. && FMath::Abs(M.Y) < 2.6)) { ++In; Who += TEXT(" ")+Npc->GetName(); }
		}
		const int32 Air = Site.Carrying() ? Site.Carrying()->Hangs(Site, 25.) : 0;
		Held = FMath::Max(Held, Near); UnderAtOnce = FMath::Max(UnderAtOnce, In); Hanging = FMath::Max(Hanging, Air);
		UnderHer += BerthedFor > 6. && In > 0;
		UE_LOG(LogTemp, Display, TEXT("[berth] %.0f s, %s for %.0f s: %d near, %d in or under her, %d pallets in the air%s"), Time, *Ship->Class().Name, BerthedFor, Near, In, Air, *Who);
	}
	// At eye height, from where one sees both her and most of those about her; looked for again when they have gone. (Three films of four had nobody in them.)
	const FVector Hull = Ship->FromShipM(FVector(Half.X*.2, 0., -.2));
	FCollisionQueryParams Query(FName(TEXT("BerthLens")), true, &Walker);
	const auto Sees = [&](const FVector& Eye, const FVector& At, const AActor* But)
	{
		FCollisionQueryParams Free = Query; Free.AddIgnoredActor(But);
		return !Site.GetWorld()->LineTraceTestByChannel(Eye, At, ECC_Visibility, Free);
	};
	// (With the light. Against it a dark ship and her crew were one black shape.)
	FVector Light = FVector::ZeroVector;
	if (TActorIterator<ADirectionalLight> It(Site.GetWorld()); It) { Light = It->GetActorForwardVector(); }
	const FVector Sun = FVector::VectorPlaneProject(Light, Up).GetSafeNormal();
	const auto Shown = [&](const FVector& Eye, const FVector& Way, FVector& Middle)
	{
		double Sum = 0.; Middle = FVector::ZeroVector;
		for (AActor* Each : Site.Folk())
		{
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
			if (!Npc || Npc->IsHidden()) { continue; }
			const FVector Head = Npc->Feet()+Up*140.-Eye;
			const double Off = Head.Size();
			if (Off < 330. || Off > 2600. || Head.Dot(Way) < .8*Off || !Sees(Eye, Eye+Head, Npc)) { continue; }
			// (A figure at twenty metres is a mark on the picture, and one in her shade hardly that: of fourteen about the big ship one saw three.)
			const double Much = FMath::Clamp(950./Off, .3, 1.3)*(Light.IsZero() || Sees(Eye+Head, Eye+Head-Light*4000., Npc) ? 1. : .35);
			Sum += Much; Middle += (Eye+Head)*Much;
		}
		if (Sum > 0.) { Middle /= Sum; }
		return Sum;
	};
	FVector Among;
	BerthLook -= Dt;
	// (Somebody came to a stand before the lens, and the ship was behind their shoulders for ten seconds.)
	const auto Fills = [&](const FVector& Eye, const FVector& Way)
	{
		return Site.Folk().ContainsByPredicate([&](const AActor* Each)
		{
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
			const FVector Head = Npc && !Npc->IsHidden() ? Npc->Feet()+Up*150.-Eye : FVector::ZeroVector;
			return !Head.IsZero() && Head.Size() < 260. && Head.Dot(Way) > .6*Head.Size();
		});
	};
	BerthHid = !BerthEye.IsZero() && Fills(BerthEye, (Hull-BerthEye).GetSafeNormal()) ? BerthHid+Dt : 0.;
	if (BerthEye.IsZero() || BerthHid > 1.2 || (BerthLook <= 0. && BerthedFor > 5. && Shown(BerthEye, (Hull-BerthEye).GetSafeNormal(), Among) < 1.9))
	{
		BerthLook = 7.; BerthHid = 0.;
		double Best = -1.e9;
		FVector Found = FVector::ZeroVector;
		for (int32 Turn = 0; Turn < 24; ++Turn) for (const double Out : {5., 8.5, 12.})
		{
			const FVector Side = (Ship->GetActorForwardVector()*(Half.X+Out)*FMath::Cos(Turn*UE_DOUBLE_TWO_PI/24.)+Ship->GetActorRightVector()*(Half.Y+Out)*FMath::Sin(Turn*UE_DOUBLE_TWO_PI/24.))*100.;
			FVector Floor;
			if (!Site.ValidateAndSnapSpawnFloor(Ship->GetActorLocation()+Side-Up*Ship->Class().GearM*100., Floor, false, true)) { continue; }
			const FVector Eye = Floor+Up*170., Way = (Hull-Eye).GetSafeNormal();
			double Wall = 260.;
			for (int32 Ray = 0; Ray < 12; ++Ray) { FHitResult Hit; const FVector Goes = FVector::VectorPlaneProject(Way, Up).GetSafeNormal().RotateAngleAxis(30.*Ray, Up); if (Site.GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye+Goes*260., ECC_Visibility, Query)) { Wall = FMath::Min(Wall, Hit.Distance); } }
			if (Wall < 160. || Fills(Eye, Way)) { continue; }
			double Mark = 0.;
			for (const double On : {-.6, 0., .6}) { Mark += 1.4*Sees(Eye, Ship->FromShipM(FVector(Half.X*On, 0., 0.)), Ship); }
			FVector There;
			Mark += FMath::Min(Shown(Eye, Way, There), 6.)-.06*Out+.5*Ship->GetActorForwardVector().Dot(-Way)+1.8*Way.Dot(Sun);
			if (Mark > Best) { Best = Mark; Found = Eye; }
		}
		if (!Found.IsZero()) { BerthEye = Found; }
		else if (BerthEye.IsZero()) { BerthEye = Ship->FromShipM(FVector(Half.X+7., Half.Y*.7+6., 1.7-Ship->Class().GearM)); }
		if (const APlayerController* Player = Site.GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager) { Player->PlayerCameraManager->SetGameCameraCutThisFrame(); }
		BerthAim = FVector::ZeroVector;
		UE_LOG(LogTemp, Display, TEXT("[berth] seen from %.0f m off her middle, mark %.1f"), FVector::Dist(BerthEye, Hull)*.01, Best);
	}
	// (At her, and a third of the way towards those who are in the picture.)
	const double Many = Shown(BerthEye, (Hull-BerthEye).GetSafeNormal(), Among);
	const FVector Goal = Many > 0. ? FMath::Lerp(Hull, Among, .33) : Hull;
	BerthAim = BerthAim.IsZero() ? Goal : FMath::VInterpTo(BerthAim, Goal, static_cast<float>(Dt), .8f);
	const FVector To = BerthAim;
	SpaceReviewCamera::Track(Camera, Walker, [At=BerthEye, To, Up](ACameraActor& Lens, ASpaceCharacter&)
	{
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(To-At, Up).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(80.f);
	});
}

bool FSpaceCarryTake::Finish(const FString& ShotDir, FString& Note)
{
	if (Stage == 828 && FParse::Param(FCommandLine::Get(), TEXT("BerthSwap")))
	{
		Note = FString::Printf(TEXT("ships=%d, near at once=%d, seconds with somebody in or under her (from the 6th second)=%d, most at once=%d, pallets in the air=%d"), Berthed+1, Held, UnderHer, UnderAtOnce, Hanging);
		return Berthed == 3 && Held > 0 && UnderHer == 0 && Hanging == 0;
	}
	if (Stage == 824 && Day()) { return FinishDay(ShotDir, Note); }
	if (Stage == 828 && FParse::Param(FCommandLine::Get(), TEXT("RideAlong"))) { Note = FString::Printf(TEXT("shut in=%d, rode=%d, off again=%d, phase %d"), Rider.IsValid(), bRode, bOffAgain, RidePhase); return bRode && bOffAgain; }
	if (Stage == 828) { Note = FString::Printf(TEXT("people=%d frames=%d loads_moved=%d, still in her at the end=%d"), Held, Rows, Moved, StillIn); return Held > 0 && Moved > 0 && StillIn == 0; }
	if (Stage == 824) { Note = FString::Printf(TEXT("people=%d frames=%d loads_moved=%d"), Held, Rows, Moved); return Held > 0 && Moved > 0; }
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("carry_%d.csv"), Stage)));
	const double Mean = Held ? Short/Held : 99.;
	Note = FString::Printf(TEXT("people=%d rows=%d set_down=%d off_place=%.1fcm short=%.2f/%.1fcm foot_step=%.1fcm"), Hands.Num(), Rows, Done, WorstOff, Mean, WorstShort, Slid);
	Note += FString::Printf(TEXT(" in_the_air=%d"), SpaceDailySets::Aloft());
	return SpaceDailySets::Aloft() == 0 && Rows > 200 && Done >= (Stage == 830 ? 0 : Stage == 826 ? 1 : 2) && WorstOff < 3. && Mean < 1. && WorstShort < 6. && Slid < 3.;
}
