#include "SpaceWarship.h"

#include "SpaceEffects.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "PlanetActor.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"

namespace SpaceWarshipPart
{
	double Unit(uint32& Dice)
	{
		Dice = Dice * 1664525u + 1013904223u;
		return (Dice >> 8) / 16777216.0;
	}

	constexpr double PointBoltCm = 180000.0;  // a point-defence turret's shot: 1.8 km a second on top of the ship's speed
	constexpr double MainBoltCm = 450000.0;   // a main gun's: 4.5 km a second
}

const FSpaceWarshipKind& FSpaceWarshipKind::Of(const ESpaceWarshipClass Which)
{
	// Name, model, scale, hull, shield, speed m/s, turn deg/s, main guns, point defence, main range m, security, crew, hangar.
	static FSpaceWarshipKind Kinds[] = {
		{TEXT("corvette"), TEXT("halcyon"), 1.0, 900.0, 700.0, 190.0, 22.0, 2, 2, 9000.0, 6, 20, 0},
		{TEXT("frigate"), TEXT("halcyon"), 1.5, 1700.0, 1200.0, 160.0, 15.0, 3, 3, 11000.0, 10, 40, 0},
		{TEXT("destroyer"), TEXT("bastion"), 1.25, 2600.0, 1800.0, 140.0, 11.0, 4, 4, 13000.0, 14, 70, 0},
		{TEXT("cruiser"), TEXT("bastion"), 1.9, 5200.0, 3600.0, 115.0, 7.0, 6, 6, 15000.0, 24, 140, 0},
		{TEXT("carrier"), TEXT("bastion"), 1.0, 2400.0, 2000.0, 105.0, 7.0, 1, 4, 10000.0, 16, 90, 10},
	};
	// A fleet's carrier is the Citadel, where she has been built: three times the Bastion's length, her hangar through
	// her from stern to bow, eight point-defence turrets of her own. (Without her, the Bastion stands in as before.)
	static bool bChosen = false;
	if (!bChosen)
	{
		bChosen = true;
		SpaceShips::LoadBuilt();
		if (SpaceShips::Has(TEXT("citadel")) && !FParse::Param(FCommandLine::Get(), TEXT("OldCarrier")))
		{
			Kinds[4] = {TEXT("carrier"), TEXT("citadel"), 1.0, 3600.0, 2800.0, 100.0, 5.5, 2, 8, 11000.0, 22, 220, 10};
		}
	}
	return Kinds[FMath::Clamp(static_cast<int32>(Which), 0, static_cast<int32>(ESpaceWarshipClass::Count) - 1)];
}

const TCHAR* ASpaceWarship::PartName(const EPart Which)
{
	static const TCHAR* Names[] = {TEXT("engines"), TEXT("shields"), TEXT("guns"), TEXT("hangar"), TEXT("bridge")};
	return Names[FMath::Clamp(static_cast<int32>(Which), 0, 4)];
}

ASpaceWarship::ASpaceWarship()
{
	HitBox = CreateDefaultSubobject<UBoxComponent>(TEXT("HitBox"));
	HitBox->SetupAttachment(GetRootComponent());
	HitBox->SetCollisionProfileName(TEXT("BlockAll"));
	HitBox->SetCanEverAffectNavigation(false);
}

void ASpaceWarship::LaunchWarship(ASpaceBattle* InBattle, const ESpaceWarshipClass InClass, const ESpaceFaction InFaction, const int32 InTeam, const uint32 Seed, const FString& InName)
{
	ShipClass = InClass;
	Named = InName;
	const FSpaceWarshipKind& K = Kind();
	// As a craft of its side (a fighter, as far as who it fights goes), then made a warship.
	Launch(InBattle, 0, Seed, InFaction, ESpaceCraftRole::Fighter, GetActorLocation());
	Command.bActive = true;
	Command.Team = InTeam;
	SpaceShips::LoadBuilt();
	const FSpaceShipClass& Model = SpaceShips::Class(K.Model);
	Body->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *(Model.Mesh + TEXT(".") + FPaths::GetBaseFilename(Model.Mesh))));
	Body->EmptyOverrideMaterials(); // (the fighter's paint was for the fighter's model)
	Body->SetRelativeScale3D(FVector(K.Scale));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Shots stop at the box round her hull.
	HitBox->SetRelativeLocation(Model.HullMiddleM * 100.0 * K.Scale);
	HitBox->SetBoxExtent(Model.HullHalfM * 100.0 * K.Scale);
	LengthMeters = (Model.HullHalfM.X * 2.0) * K.Scale;
	NozzlesCm.Reset();
	for (const FVector4& Each : Model.NozzlesM)
	{
		NozzlesCm.Add(Each * 100.0 * K.Scale);
	}
	ShellMiddleCm = Model.HullMiddleM * 100.0 * K.Scale;
	ShellHalfCm = Model.HullHalfM * 100.0 * K.Scale;
	MaxShield = ShieldPoints = K.Shield;
	MaxHull = HullPoints = K.Hull;
	Security = K.Security;
	Aboard = K.Hangar;
	Spare = K.Hangar / 2;
	DoorM = Model.DeckDoorM * K.Scale;
	DoorOut = Model.DeckDoorOut.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	CaptainSkill = static_cast<int32>(Seed % 4);
	CrewSkill = 1 + static_cast<int32>((Seed / 4) % 3);
	BuildTurrets(Model);
	// What of her folds away for flight (her gear, a ramp that is also the door of a hall in her side) she carries
	// folded: without them her wells and that doorway would stand open to space.
	for (UStaticMeshComponent* Each : Stowed)
	{
		if (Each)
		{
			Each->DestroyComponent();
		}
	}
	Stowed.Reset();
	const TArray<FTransform> Poses = ASpaceShip::PartPoses(Model, [](const FSpacePartSpec& Part) { return Part.Drive == TEXT("gear") || Part.Drive == TEXT("ramp") ? 0.0 : 1.0; });
	for (int32 Index = 0; Index < Model.Parts.Num(); ++Index)
	{
		const FSpacePartSpec& Part = Model.Parts[Index];
		UStaticMesh* Mesh = Part.Drive == TEXT("gear") || Part.Drive == TEXT("ramp") ? LoadObject<UStaticMesh>(nullptr, *(Part.Mesh + TEXT(".") + FPaths::GetBaseFilename(Part.Mesh))) : nullptr;
		if (!Mesh)
		{
			continue;
		}
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this);
		Piece->SetStaticMesh(Mesh);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCanEverAffectNavigation(false);
		// (Against her own frame, as her body is, at her body's scale.)
		Piece->SetupAttachment(GetRootComponent());
		Piece->SetRelativeTransform(FTransform(Poses[Index].GetRotation(), Poses[Index].GetTranslation() * K.Scale, Poses[Index].GetScale3D() * K.Scale));
		Piece->RegisterComponent();
		Stowed.Add(Piece);
	}
}

void ASpaceWarship::BuildTurrets(const FSpaceShipClass& Model)
{
	const FSpaceWarshipKind& K = Kind();
	UStaticMesh* BaseMesh = !Model.TurretBase.IsEmpty() ? LoadObject<UStaticMesh>(nullptr, *(Model.TurretBase + TEXT(".") + FPaths::GetBaseFilename(Model.TurretBase))) : nullptr;
	UStaticMesh* GunsMesh = !Model.TurretGuns.IsEmpty() ? LoadObject<UStaticMesh>(nullptr, *(Model.TurretGuns + TEXT(".") + FPaths::GetBaseFilename(Model.TurretGuns))) : nullptr;
	TurretPivotM = Model.TurretPivotM;
	TurretMuzzlesM = Model.TurretMuzzlesM;
	TurretScale = K.Scale * (Kind().MainGuns >= 4 ? 1.5 : 1.15);
	// The model's own mounts first, then more along her back and belly for the heavier classes.
	const int32 Count = K.MainGuns + K.PointDefence;
	const FVector Half = Model.HullHalfM * K.Scale;
	const FVector Middle = Model.HullMiddleM * K.Scale;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FTurret Turret;
		if (Index < Model.Turrets.Num())
		{
			Turret.MountM = Model.Turrets[Index].MountM * K.Scale;
			Turret.Up = Model.Turrets[Index].Up;
			Turret.Forward = Model.Turrets[Index].Forward;
		}
		else
		{
			const int32 Extra = Index - Model.Turrets.Num();
			const bool bBelly = Extra % 2 == 1;
			const double Along = -0.55 + 1.1 * ((Extra / 2) + 0.5) / FMath::Max((Count - Model.Turrets.Num() + 1) / 2, 1);
			Turret.MountM = Middle + FVector(Half.X * Along, (Extra % 4 < 2 ? 0.35 : -0.35) * Half.Y, bBelly ? -Half.Z * 0.92 : Half.Z * 0.92);
			Turret.Up = bBelly ? -FVector::UpVector : FVector::UpVector;
			Turret.Forward = FVector::ForwardVector;
		}
		// (The main guns are the first of them: the biggest mounts; the rest track fighters.)
		Turret.bPointDefence = Index >= K.MainGuns;
		if (BaseMesh && GunsMesh)
		{
			const auto Mesh = [this](UStaticMesh* Of)
			{
				UStaticMeshComponent* Out = NewObject<UStaticMeshComponent>(this);
				Out->SetupAttachment(GetRootComponent());
				Out->SetMobility(EComponentMobility::Movable);
				Out->SetStaticMesh(Of);
				Out->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Out->SetRelativeScale3D(FVector(TurretScale));
				Out->RegisterComponent();
				TurretMeshes.Add(Out);
				return Out;
			};
			Turret.Base = Mesh(BaseMesh);
			Turret.Guns = Mesh(GunsMesh);
			if (Turret.bPointDefence)
			{
				Turret.Base->SetRelativeScale3D(FVector(TurretScale * 0.6));
				Turret.Guns->SetRelativeScale3D(FVector(TurretScale * 0.6));
			}
		}
		Turrets.Add(Turret);
	}
	TickTurrets(0.0);
}

void ASpaceWarship::Tick(const float DeltaSeconds)
{
	AActor::Tick(DeltaSeconds);
	using namespace SpaceWarshipPart;
	const double Dt = DeltaSeconds;
	if (!IsAlive())
	{
		// She does not vanish: she drifts on, burning, fires breaking out along her; then the blast that ends her, and
		// what is left of her tumbling apart.
		DeadFor += Dt;
		SetActorLocation(GetActorLocation() + VelocityCm * Dt);
		ASpaceEffects* Show = Battle ? Battle->Effects() : nullptr;
		if (!bGone && Show)
		{
			BreakClock -= Dt;
			if (BreakClock <= 0.0)
			{
				BreakClock = 0.1 + 0.28 * FMath::FRand();
				const FVector At = GetActorTransform().TransformPositionNoScale(ShellMiddleCm + FVector(FMath::FRandRange(-0.9, 0.9) * ShellHalfCm.X, FMath::FRandRange(-0.8, 0.8) * ShellHalfCm.Y, FMath::FRandRange(-0.6, 0.9) * ShellHalfCm.Z));
				Show->Burst(At, 4.0 + 7.0 * FMath::FRand() * FMath::Min(LengthMeters / 60.0, 2.0), VelocityCm);
			}
		}
		if (!bGone && DeadFor > 2.6)
		{
			bGone = true;
			if (Show)
			{
				const FVector Middle = GetActorTransform().TransformPositionNoScale(ShellMiddleCm);
				for (int32 Index = 0; Index < 5; ++Index)
				{
					Show->Burst(Middle + GetActorForwardVector() * (Index - 2.0) * LengthMeters * 20.0 + FMath::VRand() * LengthMeters * 12.0, (Index == 2 ? 30.0 : 16.0) + LengthMeters * 0.12, VelocityCm);
				}
				Show->Wreck(Middle, VelocityCm, LengthMeters * 100.0, 26);
			}
			Body->SetVisibility(false);
			for (UStaticMeshComponent* Each : TurretMeshes)
			{
				if (Each)
				{
					Each->SetVisibility(false);
				}
			}
		}
		if (DeadFor > 7.0)
		{
			Destroy();
		}
		return;
	}
	SinceHit += Dt;
	Life += Dt;
	ShowEngines(Dt);
	SpecialLeft = FMath::Max(SpecialLeft - Dt, 0.0);
	SpecialRest = FMath::Max(SpecialRest - Dt, 0.0);
	// Shields come back when left alone, as their generators allow; engineers mend, first what the captain says.
	if (SinceHit > 6.0 && Part(EPart::Shields) > 0.25)
	{
		ShieldPoints = FMath::Min(MaxShield, ShieldPoints + MaxShield * 0.02 * Part(EPart::Shields) * Dt);
	}
	MendClock -= Dt;
	if (MendClock <= 0.0)
	{
		MendClock = 1.0;
		int32 Worst = static_cast<int32>(RepairFirst);
		if (Parts[Worst] >= 0.999)
		{
			for (int32 Index = 0; Index < static_cast<int32>(EPart::Count); ++Index)
			{
				Worst = Parts[Index] < Parts[Worst] ? Index : Worst;
			}
		}
		// (Not while she is being hit hard, and not what is wholly gone: that wants a yard.)
		if (SinceHit > 3.0 && Parts[Worst] > 0.02)
		{
			Parts[Worst] = FMath::Min(Parts[Worst] + 0.004 * (1.0 + 0.5 * CrewSkill), 1.0);
		}
	}
	// A carrier readies her spare fighters, one at a time, as her deck crew can.
	if (Kind().Hangar > 0 && Spare > 0 && Aboard < Kind().Hangar)
	{
		DeckClock += Dt * Part(EPart::Hangar);
		if (DeckClock > 40.0)
		{
			DeckClock = 0.0;
			--Spare;
			++Aboard;
		}
	}
	TickHelm(Dt);
	TickTurrets(Dt);
	TickBoarding(Dt);
}

bool ASpaceWarship::IsDisabled() const
{
	return IsAlive() && (Part(EPart::Engines) < 0.15 || (ShieldPoints < 1.0 && HullPoints < MaxHull * 0.35));
}

void ASpaceWarship::TickHelm(const double Dt)
{
	const FSpaceWarshipKind& K = Kind();
	const double Drive = 0.12 + 0.88 * Part(EPart::Engines);
	// (All ahead full: the engines pushed past what they like; come about: slowed to turn short.)
	const ESpecial Ordered = SpecialNow();
	const double Push = Ordered == ESpecial::AllAheadFull ? 1.4 : Ordered == ESpecial::ComeAbout ? 0.7 : 1.0;
	const double Twist = Ordered == ESpecial::AllAheadFull ? 0.7 : Ordered == ESpecial::ComeAbout ? 2.0 : 1.0;
	const double MaxSpeed = K.SpeedMps * 100.0 * Drive * Push;
	const double Accel = MaxSpeed / 9.0;
	const FVector Here = GetActorLocation();
	// Where she is to be: her place in her formation, moving as it moves.
	const FVector Station = Command.bActive ? Command.StationCm : Bound;
	const FVector Drift = Command.bActive ? Command.StationVelocity : FVector::ZeroVector;
	FVector Want = Drift + (Station - Here) * 0.22;
	// Clear of other big ships: pushed off them, the harder the nearer.
	if (Battle)
	{
		for (const ASpaceRaider* Other : Battle->Craft())
		{
			const ASpaceWarship* Big = Other != this && Other->IsCapital() && Other->IsAlive() ? Cast<ASpaceWarship>(Other) : nullptr;
			if (!Big)
			{
				continue;
			}
			const FVector Away = Here - Big->GetActorLocation();
			const double Room = (LengthMeters + Big->LengthM()) * 100.0 * 0.85;
			const double Far = Away.Size();
			if (Far < Room)
			{
				Want += Away.GetSafeNormal() * MaxSpeed * (1.0 - Far / Room) * 1.5;
			}
		}
	}
	// Clear of the ground: near a world, whatever of her way is downward is taken out, and low down she climbs.
	if (const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>(); Game && Game->World())
	{
		if (const APlanetActor* Body = Game->BodyAt(Here))
		{
			const FVector Out = Body->UpAt(Here);
			const double Height = FVector::Dist(Here, Body->GetActorLocation()) - Body->Terrain().radiusM() * 100.0;
			const double Sink = FVector::DotProduct(Want, Out);
			if (Height < 3000000.0 && Sink < 0.0)
			{
				Want -= Out * Sink * FMath::Clamp(1.0 - (Height - 1500000.0) / 1500000.0, 0.0, 1.0);
			}
			if (Height < 1500000.0)
			{
				Want += Out * MaxSpeed * 0.5;
			}
		}
	}
	Want = Want.GetClampedToMaxSize(MaxSpeed);
	VelocityCm += (Want - VelocityCm).GetClampedToMaxSize(Accel * Dt);
	SetActorLocation(Here + VelocityCm * Dt);
	// Which way she faces: her broadside to what her main guns are on, if anything is in reach; else the way her
	// formation faces (or the way she is going, going fast).
	FVector Face = Command.FacingCm.GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
	FVector Aim;
	const AActor* Main = Command.Target.Get();
	const ASpaceRaider* MainCraft = Cast<ASpaceRaider>(Main);
	if (!(Main && (!MainCraft || MainCraft->IsAlive()) && FVector::Dist(Main->GetActorLocation(), Here) < K.MainRangeM * 140.0))
	{
		Main = nullptr;
		double Best = K.MainRangeM * 120.0;
		for (const ASpaceRaider* Other : Battle ? Battle->Craft() : TArray<ASpaceRaider*>())
		{
			if (Other->IsCapital() && Other->IsAlive() && IsFoe(Other) && FVector::Dist(Other->GetActorLocation(), Here) < Best)
			{
				Best = FVector::Dist(Other->GetActorLocation(), Here);
				Main = Other;
			}
		}
	}
	if (Main && Command.Stance != EStance::HoldFire)
	{
		const FVector To = (Main->GetActorLocation() - Here).GetSafeNormal();
		const FVector Across = FVector::CrossProduct(GetActorUpVector(), To).GetSafeNormal(UE_SMALL_NUMBER, Face);
		Face = FVector::DotProduct(Across, GetActorForwardVector()) >= 0.0 ? Across : -Across;
	}
	else if (VelocityCm.Size() > MaxSpeed * 0.6)
	{
		Face = VelocityCm.GetSafeNormal();
	}
	const FVector Up = (GetActorUpVector() - Face * FVector::DotProduct(GetActorUpVector(), Face)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FQuat Now = GetActorQuat();
	const FQuat Goal = FRotationMatrix::MakeFromXZ(Face, Up).ToQuat();
	const double Angle = FMath::RadiansToDegrees(Now.AngularDistance(Goal));
	const double Step = K.TurnDegPerSec * Drive * Twist * Dt;
	SetActorRotation(Angle <= Step || Angle < 1.0e-3 ? Goal : FQuat::Slerp(Now, Goal, Step / Angle));
	AngularDeg = Angle;
}

FVector ASpaceWarship::Lead(const AActor* Target, const FVector& FromCm, const double BoltCm) const
{
	FVector Velocity = FVector::ZeroVector;
	if (const ASpaceRaider* Craft = Cast<ASpaceRaider>(Target))
	{
		Velocity = Craft->Velocity();
	}
	else if (const ASpaceShip* Flown = Cast<ASpaceShip>(Target))
	{
		Velocity = Flown->Velocity();
	}
	const FVector At = Target->GetActorLocation();
	const double Flight = FVector::Dist(At, FromCm) / BoltCm;
	return At + (Velocity - VelocityCm) * Flight;
}

AActor* ASpaceWarship::TurretTarget(const FTurret& Turret, FVector& OutAimCm) const
{
	using namespace SpaceWarshipPart;
	if (!Battle || Command.Stance == EStance::HoldFire)
	{
		return nullptr;
	}
	const FVector Mount = GetActorTransform().TransformPositionNoScale(Turret.MountM * 100.0);
	const FQuat Frame = GetActorQuat() * FRotationMatrix::MakeFromXZ(Turret.Forward, Turret.Up).ToQuat();
	const double Reach = Turret.bPointDefence ? 400000.0 : Kind().MainRangeM * 100.0;
	const double Bolt = Turret.bPointDefence ? PointBoltCm : MainBoltCm;
	AActor* Best = nullptr;
	double BestScore = 1.0e18;
	const auto Consider = [&](AActor* Other, const bool bCapital)
	{
		const FVector Aim = Lead(Other, Mount, Bolt);
		const double Far = FVector::Dist(Aim, Mount);
		if (Far > Reach)
		{
			return;
		}
		// (Only what is on its own side of the hull.)
		const FVector Local = Frame.UnrotateVector(Aim - Mount);
		const double Pitch = FMath::Atan2(Local.Z, FVector2D(Local.X, Local.Y).Size());
		if (Pitch < -0.1 || Pitch > 1.45)
		{
			return;
		}
		// Point defence: fighters (a capital ship only when nothing else is near); main guns: capital ships, her
		// captain's target first, fighters only when nothing bigger is in reach.
		double Score = Far;
		Score *= Turret.bPointDefence ? (bCapital ? 6.0 : 1.0) : (bCapital ? 1.0 : 5.0);
		Score *= Other == Command.Target.Get() ? 0.3 : 1.0;
		if (Score < BestScore)
		{
			BestScore = Score;
			Best = Other;
			OutAimCm = Aim;
		}
	};
	for (ASpaceRaider* Other : Battle->Craft())
	{
		if (Other->IsAlive() && !Other->HasFled() && IsFoe(Other))
		{
			Consider(Other, Other->IsCapital());
		}
	}
	ASpaceShip* Player = Battle->Player();
	if (Player && Player->HasPilotAboard() && !Player->IsWrecked() && IsFoeOfPlayer())
	{
		Consider(Player, Player->Class().Size >= 3);
	}
	return Best;
}

void ASpaceWarship::TickTurrets(const double Dt)
{
	using namespace SpaceWarshipPart;
	const FQuat Model = FRotator(0.0, -90.0, 0.0).Quaternion();
	const int32 Count = Turrets.Num();
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FTurret& Turret = Turrets[Index];
		const FQuat Mount = FRotationMatrix::MakeFromXZ(Turret.Forward, Turret.Up).ToQuat();
		// (The guns knocked about: as many as are hit are out, the rest work.)
		const bool bWorks = (Index + 0.5) / FMath::Max(Count, 1) <= Part(EPart::Guns) + 0.05;
		FVector AimCm;
		AActor* Target = bWorks && Dt > 0.0 ? TurretTarget(Turret, AimCm) : nullptr;
		FVector2D Want = Turret.Aim;
		if (Target)
		{
			const FVector Local = Mount.UnrotateVector(GetActorTransform().InverseTransformVectorNoScale(AimCm - GetActorTransform().TransformPositionNoScale(Turret.MountM * 100.0)));
			Want = FVector2D(FMath::Atan2(Local.Y, Local.X), FMath::Atan2(Local.Z, FVector2D(Local.X, Local.Y).Size()));
		}
		const double Turn = (Turret.bPointDefence ? 2.4 : 0.9) * Dt;
		Turret.Aim.X += FMath::Clamp(FMath::FindDeltaAngleRadians(Turret.Aim.X, Want.X), -Turn, Turn);
		Turret.Aim.Y += FMath::Clamp(Want.Y - Turret.Aim.Y, -Turn, Turn);
		const FQuat Base = Mount * FRotator(0.0, FMath::RadiansToDegrees(Turret.Aim.X), 0.0).Quaternion();
		const FQuat Guns = Base * FRotator(FMath::RadiansToDegrees(Turret.Aim.Y), 0.0, 0.0).Quaternion();
		const double Size = Turret.bPointDefence ? TurretScale * 0.6 : TurretScale;
		const FVector Pivot = Turret.MountM + Base.RotateVector(TurretPivotM * Size);
		if (Turret.Base && Turret.Guns)
		{
			Turret.Base->SetRelativeLocationAndRotation(Turret.MountM * 100.0, Base * Model);
			Turret.Guns->SetRelativeLocationAndRotation(Pivot * 100.0, Guns * Model);
		}
		Turret.Clock -= Dt;
		const bool bBears = Target && FMath::Abs(FMath::FindDeltaAngleRadians(Turret.Aim.X, Want.X)) < 0.06 && FMath::Abs(Want.Y - Turret.Aim.Y) < 0.06;
		if (bBears && Turret.Clock <= 0.0 && Battle)
		{
			// The better her gunners, the tighter the shooting; point defence fires fast and light, the main guns slow and hard.
			// (Braced, her gunners are holding on; locked on, they take a moment more and shoot straighter.)
			Turret.Clock = (Turret.bPointDefence ? 0.24 : 1.15) * (1.15 - 0.08 * CrewSkill) * (SpecialNow() == ESpecial::Brace ? 2.0 : SpecialNow() == ESpecial::LockOn ? 1.15 : 1.0);
			const FVector Muzzle = GetActorTransform().TransformPositionNoScale((Pivot + Guns.RotateVector(TurretMuzzlesM.Num() > 0 ? TurretMuzzlesM[0] * Size : FVector(3.0, 0.0, 0.0))) * 100.0);
			const FVector Way = (AimCm - Muzzle).GetSafeNormal();
			const FVector Spread = FMath::VRand() * ((Turret.bPointDefence ? 0.03 : 0.012) - 0.004 * CrewSkill) * (2.0 - Part(EPart::Bridge)) * (SpecialNow() == ESpecial::LockOn ? 0.5 : 1.0);
			const double Speed = Turret.bPointDefence ? PointBoltCm : MainBoltCm;
			Battle->Fire(this, Muzzle, VelocityCm + (Way + Spread).GetSafeNormal() * Speed, Turret.bPointDefence ? 3.0 : 18.0, Turret.bPointDefence ? 1.0 : 2.6);
			++ShotsFired;
		}
	}
}

void ASpaceWarship::TakeHit(const double Damage, const FVector& AtCm, AActor* By)
{
	using namespace SpaceWarshipPart;
	if (!IsAlive())
	{
		return;
	}
	SinceHit = 0.0;
	LastAttacker = By;
	bPlayersHit = Battle && By && By == Battle->Player();
	// (Fighters' guns are built for this; a warship's own main guns hit harder still: see their damage.)
	// (Braced for it: what gets through does less.)
	const double Harm = (Cast<ASpaceRaider>(By) && !Cast<ASpaceRaider>(By)->IsCapital() ? Damage * 1.8 : Damage) * (SpecialNow() == ESpecial::Brace ? 0.6 : 1.0);
	const double Soaked = FMath::Min(ShieldPoints, Harm);
	ShieldPoints -= Soaked;
	const double Through = Harm - Soaked;
	HullPoints -= Through;
	if (Battle)
	{
		// On her shields, a flare of them where they were struck; through to the hull, fire and sparks.
		if (Soaked >= Harm * 0.5)
		{
			if (ASpaceEffects* Show = Battle->Effects())
			{
				Show->ShieldFlare(this, ShellMiddleCm, ShellHalfCm, AtCm, 0.8 + Harm / 25.0);
			}
		}
		else
		{
			Battle->Burst(AtCm, 3.0, VelocityCm);
		}
	}
	// What gets through hurts what it strikes: her engines at the stern, her bridge forward, else guns, shields, hangar.
	if (Through > 0.0)
	{
		const FVector Local = GetActorTransform().InverseTransformPositionNoScale(AtCm) / 100.0;
		const double Along = Local.X / FMath::Max(LengthMeters * 0.5, 1.0);
		EPart Struck = EPart::Guns;
		if (Along < -0.45)
		{
			Struck = EPart::Engines;
		}
		else if (Along > 0.6)
		{
			Struck = EPart::Bridge;
		}
		else
		{
			const double Roll = Unit(Dice);
			Struck = Kind().Hangar > 0 ? (Roll < 0.35 ? EPart::Hangar : Roll < 0.65 ? EPart::Guns : Roll < 0.85 ? EPart::Shields : EPart::Engines)
				: (Roll < 0.45 ? EPart::Guns : Roll < 0.75 ? EPart::Shields : EPart::Engines);
		}
		double& Health = Parts[static_cast<int32>(Struck)];
		Health = FMath::Max(Health - Through / MaxHull * 2.5, 0.0);
	}
	if (HullPoints <= 0.0)
	{
		HullPoints = 0.0;
		if (Battle)
		{
			// A big ship goes up in pieces, over a few seconds (see Tick): the first of it now.
			Battle->Burst(AtCm, 12.0, VelocityCm);
			Battle->Died(this);
		}
		HitBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

FString ASpaceWarship::Title() const
{
	if (!Callsign.IsEmpty())
	{
		return Callsign;
	}
	return Named.IsEmpty() ? FString::Printf(TEXT("%s %s"), FSpaceFactions::Info(Side).Short, Kind().Name) : FString::Printf(TEXT("%s (%s)"), *Named, Kind().Name);
}

FVector ASpaceWarship::DeckDoorCm() const
{
	return GetActorTransform().TransformPositionNoScale(DoorM * 100.0);
}

ASpaceRaider* ASpaceWarship::LaunchFighter(const int32 Group, const uint32 Seed)
{
	if (Aboard <= 0 || Part(EPart::Hangar) < 0.2 || !Battle || !IsAlive())
	{
		return nullptr;
	}
	const FVector Out = GetActorTransform().TransformVectorNoScale(DoorOut);
	const FVector From = DeckDoorCm() + Out * 3000.0;
	ASpaceRaider* Fighter = GetWorld()->SpawnActor<ASpaceRaider>(From, Out.Rotation());
	if (!Fighter)
	{
		return nullptr;
	}
	Fighter->Launch(Battle, 0, Seed, Side, ESpaceCraftRole::Fighter, From + Out * 50000.0);
	Fighter->SetVelocity(VelocityCm + Out * 15000.0);
	Fighter->Command.bActive = true;
	Fighter->Command.Team = Command.Team;
	Fighter->Command.Group = Group;
	Fighter->Command.HomeCm = DeckDoorCm();
	Fighter->SetGrade(CrewSkill);
	Battle->Adopt(Fighter);
	--Aboard;
	return Fighter;
}

bool ASpaceWarship::Board(const int32 ByTeam, const ESpaceFaction ByFaction, const int32 Troops, const int32 Skill, AActor* From, const double CrossSeconds)
{
	if (!IsDisabled() || Boarders > 0 || Troops <= 0 || ByTeam == Command.Team)
	{
		return false;
	}
	Boarders = Troops;
	BoardersStart = Troops;
	BoardersShot = 0.0;
	BoardingTeam = ByTeam;
	BoardingFaction = ByFaction;
	BoarderSkill = Skill;
	// Her security, and her crew at a quarter (they fight for their ship, but are not soldiers).
	Defenders = Security + Kind().Crew * 0.25;
	DefendersStart = Defenders;
	DoorLosses = 0.0;
	BoardClock = 0.0;
	BoatLeft = FMath::Max(CrossSeconds, 0.0);
	BoardRoom = -1;
	BoardPass = -1;
	bScuttleWeighed = false;
	Defence = EDefence::HoldDoors;
	Result = FBoardingResult();
	Result.From = From;
	Result.Sent = Troops;
	if (BoatLeft <= 0.0)
	{
		BoatLeft = 0.001; // (across at the next count)
	}
	return true;
}

const TCHAR* ASpaceWarship::SpecialName(const ESpecial Which)
{
	switch (Which)
	{
	case ESpecial::Brace: return TEXT("Brace for impact");
	case ESpecial::AllAheadFull: return TEXT("All ahead full");
	case ESpecial::ComeAbout: return TEXT("Come about");
	case ESpecial::LockOn: return TEXT("Lock on");
	default: return TEXT("None");
	}
}

bool ASpaceWarship::TrySpecial(const ESpecial Which)
{
	using namespace SpaceWarshipPart;
	if (Which == ESpecial::None || !IsAlive() || !CanTrySpecial())
	{
		return false;
	}
	// The leadership check: a green captain's order is carried out a little more often than not, a veteran's always;
	// a beaten bridge makes it harder.
	const double Sure = (0.55 + 0.15 * CaptainSkill) * (0.6 + 0.4 * Part(EPart::Bridge));
	const FString Me = Title();
	if (Unit(Dice) > Sure)
	{
		SpecialRest = 10.0;
		SpecialNews.Add(FString::Printf(TEXT("%s: \"%s\" is botched"), *Me, SpecialName(Which)));
		return false;
	}
	static const double Lasts[] = {0.0, 12.0, 20.0, 10.0, 20.0};
	Special = Which;
	SpecialLeft = Lasts[static_cast<int32>(Which)];
	SpecialRest = SpecialLeft + 25.0;
	SpecialNews.Add(FString::Printf(TEXT("%s: \"%s!\""), *Me, SpecialName(Which)));
	return true;
}

ASpaceWarship::ESpecial ASpaceWarship::SpecialWanted() const
{
	if (!CanTrySpecial() || !IsAlive())
	{
		return ESpecial::None;
	}
	// Taking it hard: brace.
	if (SinceHit < 2.0 && ShieldPoints < MaxShield * 0.15 && HullPoints < MaxHull * 0.6)
	{
		return ESpecial::Brace;
	}
	const AActor* Mark = Command.Target.Get();
	if (Mark)
	{
		const FVector To = Mark->GetActorLocation() - GetActorLocation();
		const double Far = To.Size();
		const double Off = FMath::Acos(FMath::Clamp(FVector::DotProduct(To.GetSafeNormal(), GetActorForwardVector()), -1.0, 1.0));
		// Her target well round behind her: come about.
		if (Off > FMath::DegreesToRadians(110.0) && Far < Kind().MainRangeM * 150.0)
		{
			return ESpecial::ComeAbout;
		}
		// In reach of her main guns with a capital ship to shoot at: lock on.
		const ASpaceRaider* Craft = Cast<ASpaceRaider>(Mark);
		if (Far < Kind().MainRangeM * 100.0 && Craft && Craft->IsCapital())
		{
			return ESpecial::LockOn;
		}
	}
	// Far from her place in the line: all ahead full.
	if (Command.bActive && FVector::Dist(Command.StationCm, GetActorLocation()) > Kind().MainRangeM * 160.0)
	{
		return ESpecial::AllAheadFull;
	}
	return ESpecial::None;
}

FString ASpaceWarship::BoardingState() const
{
	if (Boarders <= 0)
	{
		return FString();
	}
	if (BoatLeft > 0.0)
	{
		return FString::Printf(TEXT("a boat with %d boarders crossing to her, %.0f s out"), Boarders, BoatLeft);
	}
	const FSpaceShipClass& Plans = SpaceShips::Class(Kind().Model);
	const FString Where = Plans.Passes.IsValidIndex(BoardPass) ? Plans.Passes[BoardPass].Name.Replace(TEXT("_"), TEXT(" ")) : FString(TEXT("her"));
	static const TCHAR* Ways[] = {TEXT("holding"), TEXT("counter-attacking at"), TEXT("making a last stand at")};
	return FString::Printf(TEXT("%d boarders against her %.0f, her people %s the %s %s"), Boarders, Defenders, Ways[static_cast<int32>(Defence)], *Where,
		Plans.Passes.IsValidIndex(BoardPass) && Plans.Passes[BoardPass].bStairs ? TEXT("") : TEXT("door"));
}

void ASpaceWarship::StruckTo(const int32 Team, const ESpaceFaction Faction, const int32 Survivors, const int32 Captives)
{
	Result = FBoardingResult();
	Result.Sent = Survivors;
	Result.Survivors = Survivors;
	Result.Captives = Captives;
	Result.bTaken = true;
	Result.bOver = true;
	CapturedBy = Team;
	Command.Team = Team;
	Side = Faction;
	Security = Survivors;
	Boarders = 0;
	Callsign = FString::Printf(TEXT("%s, taken"), *(Named.IsEmpty() ? FString(Kind().Name) : Named));
	Command.Target = nullptr;
	BoardingNews.Add(FString::Printf(TEXT("%s is taken: her bridge is held by the boarders, %d of her people prisoners"), *Title(), Captives));
}

void ASpaceWarship::StrikeColours(const int32 Team, const ESpaceFaction Faction)
{
	if (!IsAlive() || bStruck || CapturedBy >= 0)
	{
		return;
	}
	if (IsBeingBoarded() && Boarders > 0)
	{
		EndBoarding(false);
	}
	// (A prize crew of four from the side she struck to; all her own people prisoners.)
	StruckTo(Team, Faction, 4, Kind().Crew + Security);
	bStruck = true;
	Callsign = FString::Printf(TEXT("%s, struck"), *(Named.IsEmpty() ? FString(Kind().Name) : Named));
	BoardingNews.Reset();
}

double ASpaceWarship::StrikeChance(const double Nerve, const double Odds) const
{
	if (!IsAlive() || bStruck)
	{
		return 0.0;
	}
	// How beaten she is: her engines gone (she cannot get away), her hull and shields low, her guns silenced.
	const double Beaten = (IsDisabled() ? 0.35 : 0.0) + 0.25 * (1.0 - HullShare()) + 0.15 * (1.0 - ShieldShare()) + 0.15 * (1.0 - Part(EPart::Guns));
	// Her people's heart for it (a broken group's captains have none), and the odds about her.
	const double Heart = 1.0 - FMath::Clamp(Nerve, 0.0, 100.0) / 100.0;
	const double Outmatched = FMath::Clamp((Odds - 1.0) / 4.0, 0.0, 0.3);
	// A good captain holds out longer.
	return FMath::Clamp((Beaten * 0.7 + Heart * 0.5 + Outmatched - 0.25) * (1.0 - 0.15 * CaptainSkill), 0.0, 0.95);
}

void ASpaceWarship::EndBoarding(const bool bTaken)
{
	Result.bTaken = bTaken;
	Result.Survivors = Boarders;
	Result.bOver = true;
	if (!bTaken)
	{
		// Thrown back (or the boat lost): what is left of her own people stand to again; the boarders' survivors get
		// back to the ship they came from, if she is still there.
		Security = FMath::Min(Security, FMath::CeilToInt32(Defenders));
		if (ASpaceWarship* Home = Cast<ASpaceWarship>(Result.From.Get()); Home && Home->IsAlive() && FVector::Dist(Home->GetActorLocation(), GetActorLocation()) < 1500000.0)
		{
			Home->ReturnSecurity(Boarders);
		}
		BoardingTeam = -1;
	}
	Boarders = 0;
	BoatLeft = 0.0;
	BoardPass = -1;
	BoardRoom = -1;
}

void ASpaceWarship::TickBoarding(const double Dt)
{
	using namespace SpaceWarshipPart;
	if (Boarders <= 0)
	{
		return;
	}
	BoardClock += Dt;
	if (BoardClock < 1.0)
	{
		return;
	}
	BoardClock = 0.0;
	const FString Me = Title();
	// Across in a boat: her point defence has that long to shoot it down.
	if (BoatLeft > 0.0)
	{
		BoatLeft -= 1.0;
		// (A beaten ship's gunners have other things on their minds: a boat crossing to her mostly gets there.)
		const double Guns = Kind().PointDefence * Part(EPart::Guns);
		if (Guns > 0.0 && Unit(Dice) < 0.005 * Guns)
		{
			BoardingNews.Add(FString::Printf(TEXT("%s's guns have shot down the boarders' boat: %d lost"), *Me, Boarders));
			Result.bBoatLost = true;
			Boarders = 0;
			EndBoarding(false);
			return;
		}
		if (BoatLeft > 0.0)
		{
			return;
		}
		// Aboard, at her way in.
		const FSpaceShipClass& Plans = SpaceShips::Class(Kind().Model);
		BoardRoom = Plans.Passes.IsValidIndex(Plans.EntryPass) ? Plans.Passes[Plans.EntryPass].Room[1] : -1;
		const TArray<int32> Way = Plans.PassesBetween(BoardRoom, Plans.RoomNamed(TEXT("bridge")));
		BoardPass = Way.Num() > 0 ? Way[0] : -1;
		BoardingNews.Add(FString::Printf(TEXT("Boarders are aboard %s: %d against her %.0f"), *Me, Boarders, Defenders));
		return;
	}
	const FSpaceShipClass& Plans = SpaceShips::Class(Kind().Model);
	const int32 Bridge = Plans.RoomNamed(TEXT("bridge"));
	const auto Beyond = [&Plans](const int32 Pass, const int32 Room)
	{
		return Plans.Passes.IsValidIndex(Pass) ? (Plans.Passes[Pass].Room[0] == Room ? Plans.Passes[Pass].Room[1] : Plans.Passes[Pass].Room[0]) : -1;
	};
	const int32 Next = Beyond(BoardPass, BoardRoom);
	// Her people's way of fighting it: each doorway held from behind its edges; a counter-attack while they have the
	// numbers; at the door of the bridge itself, a last stand.
	Defence = Defenders > Boarders * 1.4 ? EDefence::CounterAttack : (Next == Bridge || BoardPass < 0) ? EDefence::LastStand : EDefence::HoldDoors;
	const double Edge = Defence == EDefence::CounterAttack ? 0.95 : Defence == EDefence::LastStand ? 1.9 : 1.5;
	// The better led, and the more wrecked she is, the better for them; her people know her, and fight for her.
	const double Attack = Boarders * (1.0 + 0.25 * BoarderSkill) * (1.4 - 0.4 * Part(EPart::Bridge));
	const double Defend = Defenders * (1.0 + 0.25 * CrewSkill) * Edge;
	const double DefLost = Attack * 0.045 * (0.6 + 0.8 * Unit(Dice));
	const double AttLost = Defend * 0.045 * (0.6 + 0.8 * Unit(Dice));
	Defenders = FMath::Max(Defenders - DefLost, 0.0);
	DoorLosses += DefLost;
	BoardersShot += AttLost;
	const int32 Down = FMath::FloorToInt32(BoardersShot);
	Boarders = FMath::Max(Boarders - Down, 0);
	BoardersShot -= Down;
	if (Boarders <= 0)
	{
		BoardingNews.Add(FString::Printf(TEXT("The boarders aboard %s are all down: she is still her own"), *Me));
		EndBoarding(false);
		return;
	}
	// Their nerve: too many lost against too many still standing, and they make for their boat.
	if (Boarders < BoardersStart * 0.4 && Defenders >= Boarders)
	{
		BoardingNews.Add(FString::Printf(TEXT("The boarders aboard %s are thrown back: %d get away to their boat"), *Me, Boarders));
		EndBoarding(false);
		return;
	}
	// A counter-attack that tells: the boarders pushed back a compartment.
	if (Defence == EDefence::CounterAttack && AttLost > DefLost * 1.6 && Plans.Passes.IsValidIndex(Plans.EntryPass) && BoardRoom != Plans.Passes[Plans.EntryPass].Room[1])
	{
		const TArray<int32> Back = Plans.PassesBetween(BoardRoom, Plans.Passes[Plans.EntryPass].Room[1]);
		if (Back.Num() > 0)
		{
			BoardPass = Back[0];
			BoardRoom = Beyond(Back[0], BoardRoom);
			DoorLosses = 0.0;
			BoardingNews.Add(FString::Printf(TEXT("%s's people have pushed the boarders back to her %s"), *Me, Plans.Compartments.IsValidIndex(BoardRoom) ? *Plans.Compartments[BoardRoom].Name : TEXT("way in")));
			return;
		}
	}
	// The doorway falls when its holders have lost a third of themselves at it, or are swamped.
	const bool bFalls = DoorLosses > FMath::Max(1.2, (Defenders + DoorLosses) * 0.3) || Boarders > Defenders * 2.2;
	if (bFalls && Next >= 0)
	{
		BoardRoom = Next;
		DoorLosses = 0.0;
		const FString Room = Plans.Compartments.IsValidIndex(Next) ? Plans.Compartments[Next].Name : FString(TEXT("decks"));
		// What is lost with each compartment: her engines, her guns, her deck.
		if (Room == TEXT("engineering"))
		{
			Parts[static_cast<int32>(EPart::Engines)] = FMath::Min(Parts[static_cast<int32>(EPart::Engines)], 0.05);
		}
		else if (Room == TEXT("gunnery") || Room == TEXT("armoury"))
		{
			Parts[static_cast<int32>(EPart::Guns)] = FMath::Min(Parts[static_cast<int32>(EPart::Guns)], 0.2);
		}
		else if (Room == TEXT("hangar") || Room == TEXT("flight_control"))
		{
			Parts[static_cast<int32>(EPart::Hangar)] = FMath::Min(Parts[static_cast<int32>(EPart::Hangar)], 0.2);
		}
		if (Next == Bridge)
		{
			// Her bridge: she is theirs, with the boarders as her security now and her people prisoners.
			Result.Captives = FMath::RoundToInt32(Defenders + Kind().Crew * 0.5);
			BoardingNews.Add(FString::Printf(TEXT("Boarders have taken %s's bridge: %d of her people are prisoners"), *Me, Result.Captives));
			CapturedBy = BoardingTeam;
			Command.Team = BoardingTeam;
			Side = BoardingFaction;
			Security = Boarders;
			Callsign = FString::Printf(TEXT("%s, taken"), *(Named.IsEmpty() ? FString(Kind().Name) : Named));
			Command.Target = nullptr;
			EndBoarding(true);
			return;
		}
		const TArray<int32> Way = Plans.PassesBetween(BoardRoom, Bridge);
		BoardPass = Way.Num() > 0 ? Way[0] : -1;
		BoardingNews.Add(FString::Printf(TEXT("Boarders have taken %s's %s"), *Me, *Room.Replace(TEXT("_"), TEXT(" "))));
	}
	// At the bridge's door, few left and a proud captain: she may be scuttled rather than struck.
	if (Defence == EDefence::LastStand && Defenders < Boarders * 0.5 && !bScuttleWeighed)
	{
		bScuttleWeighed = true;
		if (CaptainSkill >= 2 && Side != ESpaceFaction::Kites && Unit(Dice) < 0.3)
		{
			BoardingNews.Add(FString::Printf(TEXT("%s's captain has scuttled her rather than strike: she goes up with the boarders aboard"), *Me));
			Result.bScuttled = true;
			Boarders = 0;
			EndBoarding(false);
			TakeHit(1.0e7, GetActorLocation(), nullptr);
			return;
		}
	}
	if (Defenders <= 0.05)
	{
		// Nobody left to stand against them: she is theirs.
		Result.Captives = FMath::RoundToInt32(Kind().Crew * 0.5);
		BoardingNews.Add(FString::Printf(TEXT("%s has struck to her boarders: %d of her people are prisoners"), *Me, Result.Captives));
		CapturedBy = BoardingTeam;
		Command.Team = BoardingTeam;
		Side = BoardingFaction;
		Security = Boarders;
		Callsign = FString::Printf(TEXT("%s, taken"), *(Named.IsEmpty() ? FString(Kind().Name) : Named));
		Command.Target = nullptr;
		EndBoarding(true);
	}
}
