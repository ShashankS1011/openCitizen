#include "SpaceFightTake.h"
#include "SpaceFightActs.h"

#include "Materials/MaterialInterface.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceCoverGround.h"
#include "SpaceCoverMind.h"
#include "SpaceFightCharge.h"
#include "SpaceFightCost.h"
#include "SpaceFactions.h"
#include "SpaceGameMode.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

/** Real things in the place of a plain block, as near its shape as there are, and stretched to it. The block stays there unseen, to be met. */
bool FSpaceFightTake::Dress(UWorld& World, const FTransform& Where, const double WideCm, const double DeepCm, const double HighCm)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorTestWalls"));
	if (bPrior) { return false; }
	static const TCHAR* Things[] = {
		TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_deployable_cover_barricade"), TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_ammo_magazine_crate_bank"),
		TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_mobile_power_apu_cart"), TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_ordnance_loader_pallet"),
		TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_eva_suit_locker_bay"), TEXT("/Game/Art/Modular/MicroKitLivingCivic/SM_mkl_crew_locker_bank_4m"),
		TEXT("/Game/Art/Modular/MicroKitLivingCivic/SM_mkl_vending_dispenser_unit"), TEXT("/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_parcel_drop_locker_bank_4m"),
		TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_strapped_cargo_cluster"), TEXT("/Game/Art/Modular/FrontierShanty/SM_fs_crate_cluster_a"),
		TEXT("/Game/Blocks/SM_cargo_cases"), TEXT("/Game/Blocks/SM_cargo_pod"), TEXT("/Game/Blocks/SM_barricade"), TEXT("/Game/Blocks/SM_lockers"),
		TEXT("/Game/Blocks/SM_vending"), TEXT("/Game/Blocks/SM_power_cell"),
		TEXT("/Game/Blocks/SM_deck_wall"), TEXT("/Game/Blocks/SM_deck_wall_tech")}; // (no planter: what grows in it is grey at any other size; no partition: that is an arch with glass beside it, and people seemed to stand in it)
	UStaticMesh* Best = nullptr;
	int32 BestN = 1, BestTurn = 0;
	double Least = 1.e9;
	for (int32 I = 0; I < UE_ARRAY_COUNT(Things); ++I)
	{
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *(FString(Things[I])+TEXT(".")+FPaths::GetBaseFilename(Things[I])));
		if (!Mesh) { continue; }
		const FVector Size = Mesh->GetBoundingBox().GetSize();
		if (Size.GetMin() < 2.) { continue; }
		for (int32 Turn = 0; Turn < 2; ++Turn) for (int32 N = 1; N <= 4; ++N)
		{
			const double A = DeepCm/(Turn ? Size.Y : Size.X), B = WideCm/N/(Turn ? Size.X : Size.Y), H = (HighCm+3.)/Size.Z;
			// How far it is pulled out of shape, how far from its own size, and some change from one place to the next.
			const double Off = FMath::Loge(FMath::Max3(A, B, H)/FMath::Min3(A, B, H))+.5*FMath::Abs(FMath::Loge(FMath::Pow(A*B*H, 1./3.)))+.04*N+.10*((I*7+Walls.Num()*3)%5);
			if (Off < Least) { Least = Off; Best = Mesh; BestN = N; BestTurn = Turn; }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[take] %.0f x %.0f x %.0f cm of cover: %d of %s, %.2f off"), WideCm, DeepCm, HighCm, BestN, *GetNameSafe(Best), Least);
	if (!Best || Least > 1.35) { return false; }
	const FBox Box = Best->GetBoundingBox();
	const FVector Size = Box.GetSize();
	const FQuat Turned = Where.GetRotation()*FQuat(FVector::UpVector, BestTurn ? UE_HALF_PI : 0.);
	const FVector Scale(BestTurn ? WideCm/BestN/Size.X : DeepCm/Size.X, BestTurn ? DeepCm/Size.Y : WideCm/BestN/Size.Y, (HighCm+3.)/Size.Z);
	for (int32 I = 0; I < BestN; ++I)
	{
		const FVector Centre = Where.GetLocation()+Where.GetRotation().GetAxisY()*(((I+.5)/BestN-.5)*WideCm)-Upright*(HighCm*.5-6.)+Upright*((HighCm+3.)*.5-3.);
		const FTransform Put(Turned, Centre-Turned.RotateVector(Box.GetCenter()*Scale), Scale);
		AStaticMeshActor* Actor = World.SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Put);
		if (!Actor) { continue; }
		Actor->SetMobility(EComponentMobility::Movable);
		Actor->GetStaticMeshComponent()->SetStaticMesh(Best);
		Actor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Actor->FinishSpawning(Put);
		Walls.Add(Actor);
	}
	return true;
}

void FSpaceFightTake::Wall(UWorld& World, const double AheadCm, const double RightCm, const double WideCm, const double DeepCm, const double HighCm, const double TurnDeg, const bool bSeen)
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	const FVector Face = Fore.RotateAngleAxis(TurnDeg, Upright);
	const FTransform Where(FRotationMatrix::MakeFromXZ(Face, Upright).ToQuat(), At(AheadCm, RightCm)+Upright*(HighCm*.5-6.), FVector(DeepCm, WideCm, HighCm+12.)*.01);
	AStaticMeshActor* Actor = World.SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Where);
	if (!Actor) { return; }
	Actor->SetMobility(EComponentMobility::Movable);
	Actor->GetStaticMeshComponent()->SetStaticMesh(Cube);
	Actor->FinishSpawning(Where);
	// (Where nothing fits, plain concrete: the engine's own grey squares are for testing.)
	if (UMaterialInterface* Plain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Blocks/M_Block_concrete_slab.M_Block_concrete_slab"))) { Actor->GetStaticMeshComponent()->SetMaterial(0, Plain); }
	Actor->SetActorHiddenInGame(!bSeen || Dress(World, Where, WideCm, DeepCm, HighCm));
	Walls.Add(Actor);
}

bool FSpaceFightTake::FindStreet(ASpaceGameMode& Game, const TArray<FVector>& Around, FVector& From, FVector& To) const
{
	UWorld* World = Game.GetWorld();
	ASpaceNpc* Feet = World->SpawnActor<ASpaceNpc>();
	Feet->Up = Upright;
	TArray<AActor*> None;
	const auto Floor = [&](const FVector& At, FVector& Out) { return Feet->FloorUnder(At, Out); };
	double Best = 0.;
	for (int32 I = 0; I < Around.Num() && I < 60; ++I)
	{
		for (int32 J = 0; J < 8; ++J)
		{
			const FVector Way = Fore.RotateAngleAxis(J*45.+I*7., Upright);
			FVector A, B;
			if (!Floor(Around[I]-Way*800., A) || !Floor(Around[I]+Way*800., B) || FMath::Abs((A-B) | Upright) > 60.) { continue; }
			FHitResult Hit;
			if (World->LineTraceSingleByChannel(Hit, A+Upright*175., B+Upright*175., ECC_Visibility)) { continue; }
			double Score = 0.;
			for (int32 End = 0; End < 2; ++End)
			{
				SpaceCoverGround::FAsk Ask;
				Ask.World = World; Ask.Up = Upright; Ask.Ignore = &None; Ask.RadiusCm = 700.; Ask.Turn = .3;
				Ask.FloorCm = End ? B : A; Ask.ThreatFloorCm = End ? A : B; Ask.ThreatChestCm = Ask.ThreatFloorCm+Upright*130.;
				double Kinds = 0.;
				const TArray<SpaceCoverGround::FSpot> Spots = SpaceCoverGround::Find(Ask, Floor, 8);
				bool bTall = false, bLow = false;
				for (const auto& Spot : Spots) { Kinds += .5; bTall |= !Spot.bLow; bLow |= Spot.bLow; }
				Kinds += (bTall ? 1.5 : 0.)+(bLow ? 1.5 : 0.);
				Score = End ? FMath::Min(Score, Kinds)+.2*Kinds : Kinds;
			}
			if (Score > Best) { Best = Score; From = A; To = B; }
		}
	}
	Feet->Destroy();
	return Best > 1.5;
}

ASpaceNpc* FSpaceFightTake::Put(ASpaceGameMode& Game, ASpaceBattle* Battle, APlanetActor* Planet, const int32 Faction, const uint32 Seed, const double AheadCm, const double RightCm)
{
	ASpaceNpc* Npc = Game.GetWorld()->SpawnActor<ASpaceNpc>();
	const TCHAR* Looks[] = {TEXT("guard"), TEXT("worker"), TEXT("traveller")};
	const TCHAR* Look = Looks[!bSides ? Seed%3 : AheadCm < 0. ? 0 : 1+Seed%2];
	// Not in the middle of a railing: the nearest place with room for them.
	Npc->Up = Upright;
	Npc->NearCm = 300.; // (from afar the floor is the bare land)
	FVector Here = At(AheadCm, RightCm);
	if (FVector Floor; Npc->FloorUnder(Here, Floor)) { Here = Floor; }
	const auto Room = [&](const FVector& Floor) { return !Game.GetWorld()->OverlapBlockingTestByChannel(Floor+Upright*96., FRotationMatrix::MakeFromZ(Upright).ToQuat(), ECC_Visibility, FCollisionShape::MakeCapsule(34.f, 74.f)); };
	for (int32 I = 1; I < 33 && !Room(Here); ++I)
	{
		FVector Floor;
		const FVector Try = At(AheadCm, RightCm)+Fore.RotateAngleAxis(I*137.5, Upright)*(38.*FMath::Sqrt(static_cast<double>(I))+30.);
		if (Npc->FloorUnder(Try, Floor) && FMath::Abs((Floor-At(AheadCm, RightCm)) | Upright) < 40. && Room(Floor)) { Here = Floor; }
	}
	Npc->Stand(Look, Seed, Here, AheadCm < 0. ? Fore : -Fore, Upright, -1);
	Npc->Arm(Battle, Planet, Seed);
	FSpacePerson& Who = Game.Politics().Stranger(static_cast<ESpaceFaction>(Faction), 1+Seed%2, AheadCm < 0. ? TEXT("guard") : TEXT("raider"), Look, Seed);
	Who.Pack.Add(TEXT("charge_pack"), 9);
	Npc->Bind(Who.Id, Who.Name, Game.Politics().RankName(Who));
	return Npc;
}

void FSpaceFightTake::OverLand(AActor& Lens, const FVector& Up)
{
	// (It takes its height from whom it films, and stood under the meadow with somebody who had sunk into it.)
	const ASpaceGameMode* Game = Lens.GetWorld() ? Lens.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	const FVector Eye = Lens.GetActorLocation();
	const APlanetActor* Planet = Game ? Game->BodyAt(Eye) : nullptr;
	const double Under = Planet ? 30.-((Eye-Planet->GroundUnder(Eye)) | Up) : 0.;
	if (Under > 0. && Under < 600.) { Lens.SetActorLocation(Eye+Up*Under); }
}

void FSpaceFightTake::Clear()
{
	for (auto& Each : Walls) { if (Each.IsValid()) { Each->Destroy(); } }
	for (auto* List : {&Ours, &Theirs}) { for (auto& Each : *List) { if (Each.IsValid()) { Each->Destroy(); } } }
	Walls.Reset(); Ours.Reset(); Theirs.Reset();
	SpaceFightCharge::Sweep();
	SpaceCoverNotHere() = FVector::ZeroVector;
}

void FSpaceFightTake::Start(const int32 Id, ASpaceGameMode& Game, ASpaceBattle* Battle, APlanetActor* Planet, ASpaceCharacter& Walker, const int32 Owner,
	const FVector& CentreCm, const FVector& Ahead, const FVector& Up, const TArray<FVector>& Streets)
{
	Clear();
	*this = FSpaceFightTake();
	Upright = Up.GetSafeNormal();
	Fore = FVector::VectorPlaneProject(Ahead, Upright).GetSafeNormal();
	Right = Upright^Fore;
	Middle = CentreCm;
	UWorld& World = *Game.GetWorld();
	if (Id == Town)
	{
		FVector From, To;
		if (!FindStreet(Game, Streets, From, To)) { Where = TEXT(" no street with cover at both ends"); return; }
		Middle = (From+To)*.5;
		Fore = FVector::VectorPlaneProject(To-From, Upright).GetSafeNormal();
		Right = Upright^Fore;
	}
	const int32 Raiders = static_cast<int32>(ESpaceFaction::Kites);
	// The player has to be about for anybody to be drawn close to, but nobody is to see them: in a box of their own.
	const double BoothA = Id == Town ? -1900. : 0., BoothR = Id == Town ? 0. : -1500.;
	const FVector Booth = At(BoothA, BoothR);
	SpaceCoverNotHere() = Booth;
	for (int32 Side = 0; Side < 4; ++Side)
	{
		Wall(World, BoothA+(Side == 0 ? 90. : Side == 1 ? -90. : 0.), BoothR+(Side < 2 ? 0. : Side == 2 ? 90. : -90.), Side < 2 ? 200. : 12., Side < 2 ? 12. : 200., 260., 0., Id != Town);
	}
	Walker.PlaceOnFloor(Planet, Booth, Fore);
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	Guns = Battle; Ball = Planet; Sent = 0; GoneAt = -1.;
	const auto We = [&](const uint32 Seed, const double A, const double R) { Ours.Add(Put(Game, Battle, Planet, Owner, Seed, A, R)); };
	const auto They = [&](const uint32 Seed, const double A, const double R) { Theirs.Add(Put(Game, Battle, Planet, Raiders, Seed, A, R)); };
	if (Id == Town)
	{
		for (int32 I = 0; I < 3; ++I) { We(9140+I*7, -800., -130.+130.*I); They(9240+I*5, 800., -130.+130.*I); }
	}
	else if (Id == Tall) { Wall(World, -500., 0., 250., 30., 232.); Wall(World, 800., 60., 260., 40., 104.); We(9101, -900., 60.); They(9201, 1000., 60.); }
	else if (Id == Low) { Wall(World, -500., 0., 260., 42., 104.); Wall(World, 800., -40., 240., 40., 230.); We(9104, -900., 40.); They(9202, 1000., 0.); }
	else if (Id == Corner) { Wall(World, -300., -260., 520., 420., 300.); Wall(World, 800., 60., 260., 40., 104.); We(9107, -900., -120.); They(9203, 1000., 60.); }
	else if (Id == Moving)
	{
		Wall(World, -850., -200., 240., 40., 104.); Wall(World, -780., 300., 230., 30., 230.);
		Wall(World, -380., 330., 220., 40., 100.); Wall(World, -300., -330., 230., 30., 230.); Wall(World, 60., 60., 260., 40., 108.);
		Wall(World, 950., 0., 300., 40., 104.);
		We(9110, -1150., -150.); We(9113, -1150., 250.); They(9204, 1100., 0.);
	}
	else if (Id == Many)
	{
		for (const double Sign : {-1., 1.})
		{
			Wall(World, Sign*1000., -480., 240., 40., 104.); Wall(World, Sign*980., 60., 230., 30., 232.); Wall(World, Sign*1020., 560., 260., 40., 98.);
			Wall(World, Sign*560., -700.*Sign, 230., 32., 232.); Wall(World, Sign*520., 260.*Sign, 230., 42., 106.);
		}
		Wall(World, 0., -260., 260., 60., 112.); Wall(World, 30., 520., 200., 200., 240., 20.);
		for (int32 I = 0; I < 4; ++I) { We(9120+I*7, -1250., -450.+300.*I); They(9220+I*5, 1250., -450.+300.*I); }
	}
	else { Wall(World, -500., 0., 260., 42., 104.); Wall(World, -960., 260., 230., 30., 230.); Wall(World, 800., -40., 240., 40., 230.); We(9116, -760., 40.); They(9205, 1000., 0.); }
	Csv = TEXT("frame,time,phase,out,blind,weight,stress,low,round_side,speed,shots,mag,clear,foot_slide_l,foot_slide_r,wall_gap,sink,through,muzzle_past,head_over,turn,reload,part,neck,snap,pace,against,over,hipsnap,tape\n");
}

bool FSpaceFightTake::Beside(ACameraActor& Lens, const ASpaceNpc& Who, const double Dt)
{
	const FSpaceCoverMind* Mind = Who.CoverMind();
	if (!Mind || !Mind->On()) { SideAt = FVector::ZeroVector; return false; }
	const SpaceCoverGround::FSpot& Spot = Mind->Spot;
	const FVector Focus = FMath::Lerp(Spot.StandCm, Spot.OutCm, .5)+Upright*(Spot.bLow ? 78. : 104.);
	if (SideAt.IsZero() || FVector::Dist(SpotSeen, Spot.StandCm) > 60.)
	{
		SpotSeen = Spot.StandCm;
		double Best = -1.e9;
		FCollisionQueryParams Query(SCENE_QUERY_STAT(FightLens), true, &Who);
		for (int32 I = -7; I <= 7; ++I)
		{
			for (const double Far : {270., 330., 400.}) for (const double High : {20., 55., 100.})
			{
				const double Angle = I*12.;
				const FVector Eye = Focus+(Spot.Normal*FMath::Cos(FMath::DegreesToRadians(Angle))+Spot.Along*FMath::Sin(FMath::DegreesToRadians(Angle)))*Far+Upright*High;
				if (Who.GetWorld()->OverlapBlockingTestByChannel(Eye, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query)) { continue; }
				double Score = -.022*FMath::Abs(Angle-58.)-.004*FMath::Abs(Far-330.)-.006*FMath::Abs(High-55.);
				for (const FVector& Point : {Spot.StandCm+Upright*40., Spot.StandCm+Upright*(Spot.bLow ? 95. : 155.), Spot.OutCm+Upright*60., Spot.OutCm+Upright*(Spot.bLow ? 105. : 150.)})
				{
					FHitResult Hit;
					Score += !Who.GetWorld()->LineTraceSingleByChannel(Hit, Eye, Point, ECC_Visibility, Query) || Cast<ASpaceNpc>(Hit.GetActor()) ? 1.5 : 0.;
				}
				if (Score > Best) { Best = Score; SideAt = Eye; }
			}
		}
	}
	if (SideAt.IsZero()) { return false; }
	Lens.SetActorLocationAndRotation(SideAt, FRotationMatrix::MakeFromXZ(Focus-SideAt, Upright).Rotator());
	Lens.GetCameraComponent()->SetFieldOfView(52.f);
	return true;
}

void FSpaceFightTake::Step(const int32 Id, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Dt, const double Duration)
{
	const FSpaceFightCost::FScope Timed(FSpaceFightCost::Test);
	ASpaceNpc* Star = nullptr;
	for (const auto& Each : Ours) { if (Each.IsValid() && !Each->IsDead()) { Star = Each.Get(); break; } }
	if (!Star) { return; }
	// With the last of the others out of it, one more comes from behind where they were: the scene is about a fight, and one of them was over after nine of its thirty seconds.
	{
		int32 Up1 = 0;
		for (const auto& Each : Theirs) { Up1 += Each.IsValid() && !Each->IsOutOfIt() && !Each->HasGivenUp(); }
		GoneAt = Up1 > 0 || Time <= 0. ? -1. : GoneAt < 0. ? Time : GoneAt;
		ASpaceGameMode* Game = Star->GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		if (GoneAt >= 0. && Time-GoneAt > 1.5 && Sent < 3 && Duration-Time > 5. && Game && Ball.IsValid())
		{
			Theirs.Add(Put(*Game, Guns.Get(), Ball.Get(), static_cast<int32>(ESpaceFaction::Kites), 9260+Sent*7, 1900., 120.-160.*Sent));
			++Sent; GoneAt = -1.;
		}
	}
	// They know of one another from the start.
	for (int32 Team = 0; Team < 2; ++Team)
	{
		for (const auto& Each : Team ? Theirs : Ours)
		{
			if (!Each.IsValid() || Each->IsDead()) { continue; }
			if (Id != Many && Id != Hurt && Id != Town) { Each->Health = Each->MaxHealth; }
			if (Each->Foe.IsValid() && Each->Foe->IsA<ASpaceNpc>() && Each->Mood == ASpaceNpc::EMood::Fight) { continue; }
			ASpaceNpc* Best = nullptr;
			for (const auto& Other : Team ? Ours : Theirs)
			{
				// (Nor who has given up or lies wounded. Set on them anew in every frame, four winners stood with raised rifles for twenty seconds, and it passed.)
				if (Other.IsValid() && !Other->IsDead() && !Other->IsOutOfIt() && (!Best || FVector::Dist(Other->FloorAt, Each->FloorAt) < FVector::Dist(Best->FloorAt, Each->FloorAt))) { Best = Other.Get(); }
			}
			if (!Best || Time <= 0.) { continue; }
			Each->Foe = Best;
			Each->Mood = ASpaceNpc::EMood::Fight;
			Each->MoodFor = 0.;
			Each->LostFor = 0.;
			Each->bSeesFoe = true;
			Each->LastSeenCm = Best->FloorAt;
		}
	}
	// One wall, one lesson: where a single place is being looked at, nobody wanders off from it.
	const bool bStay = Id == Tall || Id == Low || Id == Corner || Id == Pressed;
	for (const auto* Each : {&Ours, &Theirs})
	{
		if (!bStay && (Each == &Ours || Id != Hurt)) { continue; }
		for (const auto& Who : *Each)
		{
			FSpaceCoverMind* Mind = Who.IsValid() ? const_cast<FSpaceCoverMind*>(Who->CoverMind()) : nullptr;
			if (Mind && Mind->On() && Mind->Blocked < 2) { Mind->PlanIn = FMath::Max(Mind->PlanIn, 3.); }
		}
	}
	const double Share = Duration > 0. ? FMath::Clamp(Time/Duration, 0., .999) : 0.;
	const int32 View = static_cast<int32>(Share*(Id == Many ? 3 : 4));
	const FVector Fixed = Middle, F = Fore, R = Right;
	SpaceReviewCamera::Track(Camera, *Star, [=, this](ACameraActor& Lens, ASpaceNpc& Subject)
	{
		// Close in, wherever nothing is between; the wide views of the whole fight stand still.
		if (Id != Many || View == 1)
		{
			// For a third of the time over their shoulder, with whoever they shoot at in the picture too.
			const bool bBoth = FMath::Fmod(Time, 9.) > 6. && Subject.Foe.IsValid();
			if (!bBoth && Beside(Lens, Subject, Dt)) { Shot.Anew(); return; }
			Shot.Toward = bBoth ? Subject.Foe->GetActorLocation() : FVector::ZeroVector;
			Shot.Upright = Upright; Shot.bByBody = true;
			Shot.Step(Lens, Subject, Dt, 300., 400., 50.f);
			OverLand(Lens, Upright);
			return;
		}
		const FVector Up = Upright;
		FVector Eye, Look;
		float Fov = 48.f;
		Eye = Fixed+R*(View == 0 ? 1080. : -420.)-F*(View == 0 ? 760. : 1750.)+Up*(View == 0 ? 400. : 280.);
		Look = Fixed-F*(View == 0 ? 80. : -200.)+Up*60.;
		Fov = 62.f;
		Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Up).Rotator());
		Lens.GetCameraComponent()->SetFieldOfView(Fov);
	});
	if (Time <= 0.) { return; }
	if (Id == Pressed && Time > 5. && Time < 11. && Time > NextShot)
	{
		NextShot = Time+.28;
		const FVector Head = Star->ChestPoint()+Upright*70.;
		ASpaceNpc::Whistle(Star->GetWorld(), Head+Fore*900., Head-Fore*900., Theirs.Num() ? Theirs[0].Get() : nullptr);
	}
	if (Id == Hurt && Time > 5. && !bStruck)
	{
		bStruck = true;
		Star->TakeHit(Star->Health*.62, Star->ChestPoint(), Theirs.Num() ? Theirs[0].Get() : nullptr);
	}

	// --- what was drawn ---
	++Frames;
	for (const auto* List : {&Ours, &Theirs}) for (const auto& Each : *List)
	{
		// An arm right through the chest is what comes of a rifle held at somebody the body is turned away from.
		const ASpaceNpc* Who = Each.Get();
		const USkeletalMeshComponent* Shape = Who && !Who->IsDead() && Who->IsMetaHumanBody() ? Who->BodyMesh() : nullptr;
		const FSpaceCoverMind* Theirs1 = Who ? Who->CoverMind() : nullptr;
		if (!Shape || !Theirs1 || Shape->GetBoneIndex(TEXT("upperarm_l")) == INDEX_NONE) { continue; }
		{
			// Settled behind something low and neither aiming nor coming back in: the crown stays under the top of it.
			double& Over1 = HeadFor.FindOrAdd(Who->GetName());
			const double Crown = ((Shape->GetSocketLocation(TEXT("head"))-Theirs1->Spot.WallCm) | Upright)+20.-Theirs1->Spot.TopCm;
			const bool bWaits = Theirs1->Weight > .95 && Theirs1->Phase == FSpaceCoverMind::EPhase::Hold && Theirs1->PhaseFor > .6 && Theirs1->Spot.bLow && !Theirs1->bKnee && Theirs1->Out < .02 && Theirs1->Blind < .02 && !Who->GoingOver() && !Who->IsDown() && !Who->Acts().bFloored;
			if (bWaits) { PeakHead = FMath::Max(PeakHead, Crown); }
			if (bWaits && Crown > 5.)
			{
				const double Had = Over1;
				Over1 += Dt; HeadAll += Dt;
				Shown += Had <= .5 && Over1 > .5;
				if (Over1 > HeadLongest) { HeadLongest = Over1; HeadBy = FString::Printf(TEXT("%s behind %.0f cm until %.2f s"), *Who->Name(), Theirs1->Spot.TopCm, Time); }
			}
			else { Over1 = 0.; }
		}
		if (Who->ActiveHeldPropId != FName(TEXT("weapon_rifle"))) { continue; }
		++Looked;
		const FVector Across = FVector::VectorPlaneProject(Shape->GetSocketLocation(TEXT("upperarm_l"))-Shape->GetSocketLocation(TEXT("upperarm_r")), Upright).GetSafeNormal();
		FVector From, Barrel = FVector::ZeroVector;
		if (!Who->MuzzleLine(From, Barrel)) { Barrel = FVector::ZeroVector; }
		const FVector Ahead = Upright^Across, Level = FVector::VectorPlaneProject(Barrel, Upright);
		if (Level.Size() > .8 && Theirs1->Blind < .05)
		{
			const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Level.GetSafeNormal() | Ahead, -1., 1.)));
			// (Waiting behind something low it is meant to lie across them, clear of the chest.)
			const bool bRests = Theirs1->Weight > .3 && Theirs1->Out < .7 && (Theirs1->Spot.bLow || Theirs1->bKnee);
			// (Nor does it say anything about somebody who lies on the ground.)
			const bool bLies = Who->IsDown() || Who->IsOutOfIt() || Who->Acts().bFloored;
			Crossed += Off > 95. && !bRests && !bLies;
			if (Off > PeakCross && !bRests && !bLies) { PeakCross = Off; CrossBy = FString::Printf(TEXT("%s at %.2f s, phase %d out %.2f weight %.2f reload %.2f"), *Who->Name(), Time, static_cast<int32>(Theirs1->Phase), Theirs1->Out, Theirs1->Weight, Who->ReloadFor); }
		}
		// A rifle held up over the head by somebody who is not shooting blind over a wall.
		Aloft += Theirs1->Blind < .05 && !Who->GoingOver() && ((Shape->GetSocketLocation(TEXT("hand_r"))-Shape->GetSocketLocation(TEXT("head"))) | Upright) > 9.;
		if (Theirs1->Weight > .95)
		{
			const double High = (Shape->GetSocketLocation(TEXT("pelvis"))-Who->FloorAt) | Upright;
			InFloor += High < 19.;
			Lowest = FMath::Min(Lowest, High);
		}
	}
	const FSpaceCoverMind* Mind = Star->CoverMind();
	const USkeletalMeshComponent* Body = Star->BodyMesh();
	if (!Mind || !Body || Body->GetBoneIndex(TEXT("foot_l")) == INDEX_NONE) { return; }
	const int32 Phase = static_cast<int32>(Mind->Phase);
	++Phases[Phase];
	Changes += Phase != Last;
	Last = Phase;
	// (Nothing here lets off more than three in a frame. More gone at once is another magazine: a pistol drawn behind the wall had counted as nine rounds at nobody.)
	if (Rounds >= 0 && Star->Mag < Rounds && Rounds-Star->Mag <= 3) { Shots += Rounds-Star->Mag; }
	Rounds = Star->Mag;
	// (When the one it looks at falls, it goes on with the next: what lies between the two of them is no leap of anybody's.)
	if (StarWas != Star->GetUniqueID()) { StarWas = Star->GetUniqueID(); StarFrame = Frames; FootDown[0] = FootDown[1] = 0; }
	const bool bSame = Frames-StarFrame > 3;
	double Slide[2] = {0., 0.};
	static const FName Balls[2] = {FName(TEXT("ball_l")), FName(TEXT("ball_r"))};
	for (int32 I = 0; I < 2; ++I)
	{
		const FVector Now = Body->GetSocketLocation(Balls[I]);
		const bool bDown = Mind->Weight >= 1. && Mind->Feet.Foot[I].Lift <= 0.;
		// (The drawn foot comes down a frame or two after the plan has it down: the end of a step is not a slide.)
		const double Over1 = (Now-Mind->Feet.Foot[I].AtCm) | Upright;
		FootLow[I] = bDown && FootDown[I] > 0 ? FMath::Min(FootLow[I], Over1) : Over1;
		if (bDown && FootDown[I] > 3 && Over1 < FootLow[I]+.7) { Slide[I] = FVector::VectorPlaneProject(Now-LastFoot[I], Upright).Size(); PeakSlide = FMath::Max(PeakSlide, Slide[I]); }
		FootDown[I] = bDown ? FootDown[I]+1 : 0;
		LastFoot[I] = Now;
	}
	// The face is a part of its own that copies the body. Where the two heads are not in one place, it has come off the collar.
	double Neck = 0.;
	{
		TInlineComponentArray<USkeletalMeshComponent*> Skins(Star);
		for (const USkeletalMeshComponent* Skin : Skins)
		{
			if (Skin == Body || !Skin->IsVisible() || !Skin->GetSkeletalMeshAsset() || !Skin->GetSkeletalMeshAsset()->GetName().Contains(TEXT("Face")) || Skin->GetBoneIndex(TEXT("head")) == INDEX_NONE) { continue; }
			Neck = FMath::Max(Neck, FVector::Dist(Skin->GetSocketLocation(TEXT("head")), Body->GetSocketLocation(TEXT("head"))));
		}
	}
	PeakNeck = FMath::Max(PeakNeck, Neck);
	// Anybody else who comes this near, and how they move: somebody going up and down in mid air was seen in the port.
	static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
	if (bTrace && Frames % 10 == 0)
	{
		for (TActorIterator<ASpaceNpc> It(Star->GetWorld()); It; ++It)
		{
			const FVector Off = It->GetActorLocation()-Star->GetActorLocation();
			if (*It == Star || FVector::VectorPlaneProject(Off, Upright).Size() > 220.) { continue; }
			UE_LOG(LogTemp, Display, TEXT("[fight] #%d frame %d near: %s up %.0f mood %d fighter %d activity %d"), Id, Frames, *It->Name(), Off | Upright,
				static_cast<int32>(It->Mood), It->bFighter, static_cast<int32>(It->ActiveScheduleDecision.Activity));
		}
	}
	// A body thrown somewhere and back within a frame or two: how far the head was, a frame ago, from the way between before and now.
	double Snap = 0., HipSnap = 0.;
	{
		const FVector Now = Body->GetSocketLocation(TEXT("head"));
		// (Swinging over a wall the head and hips do move like that: watched frame by frame, it is as it should be.)
		if (bSame && !Star->IsDead() && !Star->GoingOver()) { Snap = (HeadWas[0]-(HeadWas[1]+Now)*.5).Size(); }
		const FVector Hips = Body->GetSocketLocation(TEXT("pelvis"));
		if (bSame && !Star->IsDead()) { HipSnap = (HipsWas[0]-(HipsWas[1]+Hips)*.5).Size(); }
		HipsWas[1] = HipsWas[0];
		HipsWas[0] = Hips;
		HeadWas[1] = HeadWas[0];
		HeadWas[0] = Now;
		// (A round that strikes home does throw the head: allowed for the two frames after a real one, up to 12 cm, and written down.)
		const int32 Hits = Star->Acts().Body.Hits;
		if (Hits != HitsSeen) { HitsSeen = Hits; HitFrame = Frames; }
		const bool bStruck = Frames-HitFrame <= 2 && Snap <= 12.;
		if (Snap > 6.) { UE_LOG(LogTemp, Display, TEXT("[cover-fight] %d: head thrown %.1f cm at %.2f s, %s"), Id, Snap, Time, bStruck ? TEXT("by a round that struck them") : TEXT("by nothing that struck them")); }
		Snaps += Snap > 6. && !bStruck;
		if (Snap > PeakSnap) { PeakSnap = Snap; SnapAt = Time; }
	}
	// How fast they really go, how much of it is against the way they face, and by how much that is more than anybody could do.
	double Pace = 0., Against = 0., Over = 0.;
	{
		const FVector Now = Star->GetActorLocation();
		if (bSame && Dt > 0. && !Star->IsDead())
		{
			const FVector Going = FVector::VectorPlaneProject(Now-WasAt, Upright)/Dt;
			Pace = Going.Size();
			Against = FMath::Max(0., -(Going | Star->GetActorForwardVector()));
			if (Pace > 60.) { Over = FMath::Max(0., Pace-SpaceFootMost(Star->GetActorForwardVector(), Going, 470.)); }
		}
		WasAt = Now;
		PeakAgainst = FMath::Max(PeakAgainst, Against);
		OverFrames += Over > 45.;
	}
	double Gap = 99., Sink = 0., Past = 0., HeadOver = 0., HandIn = 0.;
	bool bThrough = false;
	const TCHAR* Worst = TEXT("-");
	FVector Muzzle, Along;
	const bool bGun = Star->MuzzleLine(Muzzle, Along);
	// Rounds that left a barrel which pointed at nobody: a rifle hanging from one hand went through a whole scene like that, and it passed.
	if (Shots > ShotsSeen && bGun && Star->Foe.IsValid() && (Along | (Star->Foe->GetActorLocation()-Muzzle).GetSafeNormal()) < .80) { Astray += Shots-ShotsSeen; }
	ShotsSeen = Shots;
	if (Mind->On() && Mind->Weight >= 1.)
	{
		++Held;
		const SpaceCoverGround::FSpot& Spot = Mind->Spot;
		const FVector Head = Body->GetSocketLocation(TEXT("head"))+Upright*8.;
		HeadOver = ((Head-Spot.WallCm) | Upright)+12.-Spot.TopCm;
		const auto Part = [&](const TCHAR* Name, const FVector& Where, const double Thick)
		{
			// (By the nearest way out of it: a barrel a finger's breadth inside a corner is not a barrel a foot deep in a wall.)
			const double Off = ((Where-Spot.WallCm) | Spot.Normal)-Thick, Beside = Spot.bRound ? ((Where-Spot.EdgeCm) | Spot.Along) : -1.e4, Above = ((Where-Spot.WallCm) | Upright)-Spot.TopCm;
			const bool bBehind = Beside < 0. && Above < 0.;
			const double Clear = Off < 0. ? FMath::Max3(Off, Beside, Above) : Off;
			// (The owner's rule: hands and fingers go into what they hold on to in every game, and nobody minds.)
			if (Name[0] == TEXT('h') && Name[1] == TEXT('a')) { if (bBehind) { HandIn = FMath::Max(HandIn, -Clear); } return; }
			if (bBehind && Clear < Gap) { Gap = Clear; Sink = FMath::Max(0., -Clear); Worst = Name; }
		};
		for (const TCHAR* Name : {TEXT("upperarm_l"), TEXT("upperarm_r")}) { Part(Name, Body->GetSocketLocation(Name), 8.5); }
		for (const TCHAR* Name : {TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("hand_l"), TEXT("hand_r")}) { Part(Name, Body->GetSocketLocation(Name), 4.); }
		for (const TCHAR* Name : {TEXT("calf_l"), TEXT("calf_r")}) { Part(Name, Body->GetSocketLocation(Name), 5.); }
		Part(TEXT("head"), Head, 10.5);
		Part(TEXT("pelvis"), Body->GetSocketLocation(TEXT("pelvis")), 13.);
		if (bGun)
		{
			Past = Mind->bOver || !Spot.bRound ? ((Muzzle-Spot.WallCm) | Upright)-Spot.TopCm : (Muzzle-Spot.EdgeCm) | Spot.Along;
			FHitResult Hit;
			FCollisionQueryParams Query(FName(TEXT("TakeGun")), true, Star);
			bThrough = Star->GetWorld()->LineTraceSingleByChannel(Hit, Muzzle-Along*70., Muzzle, ECC_Visibility, Query) && Cast<AStaticMeshActor>(Hit.GetActor()) && 70.-Hit.Distance > 12.;
			// (Shooting slantwise round a thin wall it comes out behind the far side of it, which is not in it.)
			if (bThrough || ((Muzzle-Spot.WallCm) | Spot.Normal) > -20.) { Part(TEXT("muzzle"), Muzzle, 1.5); }
			// (A muzzle that brushes the corner for a frame on its way round is not a rifle through a wall. One that is inside it is.)
			const double Out = FMath::Max3(((Muzzle-Spot.WallCm) | Spot.Normal), Spot.bRound ? (Muzzle-Spot.EdgeCm) | Spot.Along : -1.e4, ((Muzzle-Spot.WallCm) | Upright)-Spot.TopCm);
			bThrough &= Out < -6.;
			Through += bThrough;
		}
		Sunk += Sink > 12.;
		HandSunk += HandIn > 12.; PeakHand = FMath::Max(PeakHand, HandIn);
		if (Sink > PeakSink) { PeakSink = Sink; SinkIn = FString::Printf(TEXT("%s, %s out %.2f blind %.2f at %.2f s"), Worst, Phase == 2 ? TEXT("behind") : Phase == 3 ? TEXT("out") : TEXT("blind"), Mind->Out, Mind->Blind, Time); }
		if (Phase == 2 && Mind->PhaseFor > .6) { ++GapFrames; SumGap += FMath::Max(Gap, 0.); PeakGap = FMath::Max(PeakGap, Gap); }
	}
	const double Turned = LastFace.IsZero() || Dt <= 0. ? 0. : FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(LastFace | Star->GetActorForwardVector(), -1., 1.)))/Dt;
	LastFace = Star->GetActorForwardVector();
	PeakTurn = FMath::Max(PeakTurn, Turned);
	Csv += FString::Printf(TEXT("%d,%.3f,%d,%.2f,%.2f,%.2f,%.2f,%d,%.0f,%.0f,%d,%d,%d,%.2f,%.2f,%.1f,%.1f,%d,%.1f,%.1f,%.0f,%.2f,%s,%.2f,%.1f,%.0f,%.0f,%.0f,%.1f,%u\n"), Frames, Time, Phase, Mind->Out, Mind->Blind, Mind->Weight, Mind->Stress,
		static_cast<int32>(Mind->Spot.bLow), Mind->Spot.Side, Mind->Speed, Shots, Star->Mag, static_cast<int32>(Mind->bMuzzleClear), Slide[0], Slide[1], Gap, Sink, static_cast<int32>(bThrough), Past, HeadOver, Turned, Star->ReloadFor, Worst, Neck, Snap, Pace, Against, Over, HipSnap, Star->GetUniqueID());
	if (HeroAt < 0. && ((Mind && Mind->Out > .97 && Shots > 0 && Mind->On()) || Time > Duration*.6)) { HeroAt = Time; }
	if (!bHero && HeroAt >= 0. && !HeroFile.IsEmpty() && !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/HeroFile, false, false);
		bHero = true;
	}
	if (Stills < 10 && Time >= (Stills+.6)*Duration/10. && !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("fight_%d_%d.png"), Id, Stills++), false, false);
	}
}

bool FSpaceFightTake::Finish(const int32 Id, const FString& ShotDir, FString& Note)
{
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Csv, *(ShotDir/FString::Printf(TEXT("fight_%d.csv"), Id)), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	for (const auto* List : {&Ours, &Theirs}) { for (const auto& Each : *List) { Dead += !Each.IsValid() || Each->IsDead(); } }
	const FSpaceCoverMind* Mind = Ours.Num() && Ours[0].IsValid() ? Ours[0]->CoverMind() : nullptr;
	Note += FString::Printf(TEXT("%s open/run/behind/out/blind %d/%d/%d/%d/%d frames of %d, %d shots, %d moves, down %d, foot slide peak %.1f cm, into the wall peak %.1f cm (%s), off the wall mean %.1f peak %.1f cm, gun through it %d frames, places %d/%d/%d, head off the neck peak %.1f cm, thrown in one frame peak %.1f cm at %.2f s, %d times, against the facing peak %.0f cm/s, faster than feet allow %d frames, rifle across the chest %d of %d (peak %.0f deg, %s), sat in the floor %d (lowest %.0f cm), rifle over the head %d"), *Where,
		Phases[0], Phases[1], Phases[2], Phases[3], Phases[4], Frames, Shots, Mind ? Mind->Moves : 0, Dead,
		PeakSlide, PeakSink, *SinkIn, GapFrames ? SumGap/GapFrames : -1., PeakGap, Through, Mind ? Mind->Found.X : -1, Mind ? Mind->Found.Y : -1, Mind ? Mind->Found.Z : -1, PeakNeck, PeakSnap, SnapAt, Snaps, PeakAgainst, OverFrames, Crossed, Looked, PeakCross, *CrossBy, InFloor, Lowest, Aloft);
	Note += FString::Printf(TEXT(", hands in the wall peak %.1f cm, %d frames over 12 (not counted)"), PeakHand, HandSunk);
	Note += FString::Printf(TEXT(", heads over a low wall while they wait: peak %.1f cm, over 5 cm for %.2f s in all, longest %.2f s (%s), %d times over half a second"), PeakHead, HeadAll, HeadLongest, *HeadBy, Shown);
	Note += FString::Printf(TEXT(", rounds let off at nobody %d"), Astray);
	const bool bPassed = Astray < 3 && Shown == 0 && Phases[2] > 20 && (Phases[3] > 10 || Id == Pressed) && (Shots > 0 || Id == Pressed) && PeakSlide < 10. && Sunk < 5 && Through < 5 && PeakNeck < 1. && Snaps == 0 && OverFrames < 6 && Crossed < 5 && InFloor < 5 && Aloft < 5;
	UE_LOG(LogTemp, Display, TEXT("[fight] #%d passed=%d%s"), Id, bPassed, *Note);
	Clear();
	return bPassed;
}
