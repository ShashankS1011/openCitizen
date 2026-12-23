#include "SpaceBattle.h"

#include "Engine/World.h"
#include "PlanetActor.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceShipSky.h"
#include "SpaceSite.h"
#include "SpaceWyvernLift.h"

namespace
{
	planet::Vec3d PilotAxes(const FVector& Value)
	{
		return {Value.X, Value.Y, Value.Z};
	}

	FVector AirframeAxes(const planet::Vec3d& Value)
	{
		return FVector(Value.x, Value.y, Value.z);
	}
}

void ASpaceRaider::ScanRoute(const double Dt)
{
	const FVector Here = GetActorLocation();
	ScanDelay -= Dt;
	if (ScanDelay <= 0.0)
	{
		const ASpaceGameMode* Game = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
		FlightBody = Game ? Game->BodyAt(Here) : nullptr;
		// Stagger probes across a wing. Ships coasting in vacuum never query
		// terrain or trace static geometry.
		const double Phase = (PilotSeed % 17) / 17.0;
		ScanDelay = 0.65 + Phase * 0.34;
		if (const APlanetActor* WorldBody = FlightBody.Get())
		{
			const FVector Center = WorldBody->GetActorLocation();
			const double OrbitM = FVector::Dist(Here, Center) * .01;
			SurfaceRadiusM = AheadRadiusM = WorldBody->Terrain().radiusM();
			LocalSky.WindMps = spaceflight::AirDensity(*WorldBody, OrbitM - SurfaceRadiusM) > .001
				? PilotAxes(WorldBody->WindMpsAt(Here)) : planet::Vec3d();
			if (OrbitM - SurfaceRadiusM < 12000.0)
			{
				const FVector Up = WorldBody->UpAt(Here);
				const FVector Along = FVector::VectorPlaneProject(VelocityCm, Up).GetClampedToMaxSize(72000.);
				SurfaceRadiusM = FVector::Dist(WorldBody->GroundUnder(Here), Center) * .01;
				AheadRadiusM = SurfaceRadiusM;
				const double HeightM = OrbitM - SurfaceRadiusM;
				ScanDelay = HeightM < 1500.0 ? .114 + Phase * .052 : .29 + Phase * .146;
				if (HeightM < 3000.0 && Along.SizeSquared() > 40000.0)
				{
					for (const double Time : {0.91, 2.26})
					{
						const FVector Ahead = WorldBody->GroundUnder(Here + Along * Time);
						AheadRadiusM = FMath::Max(AheadRadiusM, FVector::Dist(Ahead, Center) * .01);
					}
					if (HeightM < 840.0)
					{
						// The height field cannot see tower tops and gantries.
						// Check the volume of the approaching wings at this height.
						FHitResult Hit;
						FCollisionQueryParams Query(FName(TEXT("AirTraffic")), false, this);
						if (Battle && Battle->Player())
						{
							Query.AddIgnoredActor(Battle->Player());
						}
						const float Radius = static_cast<float>(FMath::Clamp(ShellHalfCm.Y + 420., 1050., 2550.));
						if (GetWorld()->SweepSingleByObjectType(Hit, Here, Here + Along * 2.4, FQuat::Identity,
							FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(Radius), Query)
							&& (Hit.GetActor() == WorldBody || Cast<ASpaceSite>(Hit.GetActor())))
						{
							AheadRadiusM = FMath::Max(AheadRadiusM, OrbitM + 80.);
						}
					}
				}
			}
		}
	}
	if (const APlanetActor* WorldBody = FlightBody.Get())
	{
		const double OrbitM = FVector::Dist(Here, WorldBody->GetActorLocation()) * .01;
		LocalSky.Vertical = PilotAxes(WorldBody->UpAt(Here));
		LocalSky.GroundM = OrbitM - SurfaceRadiusM;
		LocalSky.AheadM = OrbitM - AheadRadiusM;
		LocalSky.Density = spaceflight::AirDensity(*WorldBody, OrbitM - WorldBody->Terrain().radiusM());
	}
	else
	{
		LocalSky = spaceflight::pilot::Sky();
	}

	TrafficDelay -= Dt;
	if (TrafficDelay > 0.0)
	{
		return;
	}
	TrafficDelay = .084 + (PilotSeed % 9) * .0048;
	Separation = {};
	if (!Battle || bRecalled || (Command.bActive && Command.bRecall))
	{
		return;
	}
	const planet::Vec3d Nose = PilotAxes(GetActorForwardVector());
	const planet::Vec3d Upright = LocalSky.GroundM < 4000.0 ? LocalSky.Vertical : PilotAxes(GetActorUpVector());
	const double OwnM = FMath::Max(ShellHalfCm.X, ShellHalfCm.Y) * .01;
	const auto ReserveRoom = [&](const FVector& PositionCm, const FVector& DriftCm, const double SizeM)
	{
		const FVector Gap = PositionCm - Here;
		if (Gap.SizeSquared() < FMath::Square(175000.0 + 100.0 * SizeM))
		{
			Separation = Separation + spaceflight::pilot::MakeRoom(Nose, Upright, PilotAxes(Gap) * .01,
				PilotAxes(DriftCm - VelocityCm) * .01, OwnM + SizeM + 16.);
		}
	};
	for (const ASpaceRaider* Nearby : Battle->Wing)
	{
		if (Nearby && Nearby != this && IsValid(Nearby) && Nearby->IsAlive())
		{
			const double SizeM = FMath::Max(Nearby->ShellHalfCm.X, Nearby->ShellHalfCm.Y) * .01;
			ReserveRoom(Nearby->GetActorLocation(), Nearby->Velocity(), SizeM);
		}
	}
	if (const ASpaceShip* Player = Battle->Player(); IsValid(Player) && !Player->IsHidden())
	{
		const FVector Half = Player->Class().HullHalfM;
		ReserveRoom(Player->GetActorLocation(), Player->Velocity(), FMath::Max(Half.X, Half.Y));
	}
}

void ASpaceRaider::FlyRoute(const double Dt, const FVector& Direction, const double SpeedCm,
	const TOptional<FVector>& MatchCm, const planet::Vec3d& SharedDeltaMps)
{
	spaceflight::pilot::Order Goal;
	Goal.SpeedMps = SpeedCm * .01;
	Goal.Skill = Skill;
	Goal.Hauling = Role == ESpaceCraftRole::Hauler;
	Goal.Evasive = Mode == EMode::Evade || bDodging;
	if (bDodging)
	{
		Goal.RollRadSec = DodgeAsk.RollRadSec;
		Goal.Drift = DodgeAsk.Drift;
		Goal.DriftMps = DodgeAsk.DriftMps;
	}
	Goal.Separation = Separation;
	Goal.Joining = MatchCm.IsSet();
	if (Goal.Joining)
	{
		Goal.MatchMps = PilotAxes(MatchCm.GetValue()) * .01;
		Goal.SharedDeltaMps = SharedDeltaMps;
	}

	FVector Way = Direction;
	if (Role == ESpaceCraftRole::Fighter && !Command.bActive && Mode == EMode::Attack
		&& !Goal.Joining && Battle && Prey.IsValid() && Prey.Get() == Battle->Player())
	{
		// Arrive along separate arcs instead of stacking the entire patrol
		// on one silhouette in the player's view. Converge for the close pass.
		const double FarM = FVector::Dist(Prey->GetActorLocation(), GetActorLocation()) * .01;
		const double Offset = FormationLane * .24 * FMath::SmoothStep(1850., 4100., FarM);
		const FVector Aside = FVector::CrossProduct(AirframeAxes(LocalSky.Vertical), Way);
		Way = (Way + Aside * Offset).GetSafeNormal(UE_SMALL_NUMBER, Direction);
	}
	Goal.Direction = PilotAxes(Way);
	spaceflight::pilot::Motion Craft;
	Craft.Forward = PilotAxes(GetActorForwardVector());
	Craft.Up = PilotAxes(GetActorUpVector());
	Craft.VelocityMps = PilotAxes(VelocityCm) * .01;
	const planet::Vec3d AdvanceM = spaceflight::pilot::Fly(Dt, LocalSky, Goal, FlightStick, Craft);
	VelocityCm = AirframeAxes(Craft.VelocityMps) * 100.;
	const FQuat Facing = FRotationMatrix::MakeFromXZ(AirframeAxes(Craft.Forward), AirframeAxes(Craft.Up)).ToQuat();
	SetActorLocationAndRotation(GetActorLocation() + AirframeAxes(AdvanceM) * 100., Facing);
}

void ASpaceRaider::FlyLander(const double Dt)
{
	if (ApproachPath.Duration <= 0.)
	{
		const ASpaceGameMode* Game = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
		FlightBody = Game ? Game->BodyAt(Bound) : nullptr;
		const APlanetActor* Host = FlightBody.Get();
		const FVector LocalUp = Host ? Host->UpAt(Bound) : GetActorUpVector();
		const FVector Nose = FVector::VectorPlaneProject(Bound - GetActorLocation(), LocalUp)
			.GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
		const FVector Right = FVector::CrossProduct(LocalUp, Nose).GetSafeNormal();
		FVector Normal = LocalUp;
		FVector Deck = Bound;
		if (Host)
		{
			const auto Level = [&](const double X, const double Y)
			{
				const FVector Ground = Host->GroundUnder(Bound + (Nose * X + Right * Y) * 100.);
				return FVector::DotProduct(Ground - Bound, LocalUp) * .01;
			};
			const double CentreM = Level(0., 0.);
			if (FMath::Abs(CentreM) < 4.0)
			{
				const spaceflight::LandingPlane Surface = spaceflight::FitWyvernFeet(CentreM,
					Level(7.45, 0.), Level(-2.20, -3.15), Level(-2.20, 3.15));
				Normal = (LocalUp - Nose * Surface.ForwardGrade - Right * Surface.RightGrade).GetSafeNormal();
				Deck += LocalUp * (Surface.HeightM * 100.);
			}
		}
		TouchdownCm = Deck + Normal * (GearM * 100.);
		ApproachPath.Begin(PilotAxes(GetActorLocation() - TouchdownCm) * .01, PilotAxes(Normal), PilotAxes(Nose));
	}
	const spaceflight::pilot::VtolPose Pose = ApproachPath.At(Life);
	LandedFor = Pose.OnGroundSec;
	if (LandedFor > 40.0)
	{
		Destroy();
		return;
	}
	const FVector To = TouchdownCm + AirframeAxes(Pose.PositionM) * 100.;
	if (const APlanetActor* Host = FlightBody.Get())
	{
		LocalSky.Vertical = PilotAxes(Host->UpAt(To));
		LocalSky.GroundM = FVector::DotProduct(To - Bound, Host->UpAt(Bound)) * .01;
		LocalSky.Density = spaceflight::AirDensity(*Host, FVector::Dist(To, Host->GetActorLocation()) * .01 - Host->Terrain().radiusM());
	}
	VelocityCm = Dt > .0001 ? (To - GetActorLocation()) / Dt : FVector::ZeroVector;
	const FQuat Facing = FRotationMatrix::MakeFromXZ(AirframeAxes(Pose.Forward), AirframeAxes(Pose.Up)).ToQuat();
	SetActorLocationAndRotation(To, Facing);
	Exterior.Contact(*this,FlightBody.Get(),Dt,Pose.Gear,Pose.Ramp,Pose.StrokeM,
		LandedFor>=0. && LandedFor<14.,planet::dot(Pose.PositionM,ApproachPath.Up));
	if (auto* Lift = Exterior.LiftDrives())
	{
		FSpaceWyvernLift::FCommand Drives;
		Drives.Planet = FlightBody.Get();
		Drives.Height = GearM + planet::dot(Pose.PositionM, ApproachPath.Up);
		Drives.VelocityCm = VelocityCm;
		Drives.Gear = Pose.Gear;
		Drives.Density = LocalSky.Density;
		Drives.bLanded = LandedFor>=0. && LandedFor<14.;
		Drives.bReady = LandedFor>13.42;
		Drives.MainDrive = LandedFor < 0. ? FMath::Clamp(VelocityCm.Size()/30000.,.0,.64)
			: FMath::SmoothStep(14.,17.,LandedFor);
		Lift->Tick(Dt, Drives);
	}
}

const TCHAR* ASpaceRaider::FlightCue() const
{
	if (HasFled()) { return TEXT("FLEEING"); }
	if (IsCapital()) { return TEXT("RANGE"); }
	if (Role == ESpaceCraftRole::Lander)
	{
		if (LandedFor < 0.) { return TEXT("LANDING"); }
		if (LandedFor < 10.2) { return TEXT("UNLOADING"); }
		if (LandedFor < 14.) { return TEXT("SEALING RAMP"); }
		return LandedFor < 19. ? TEXT("LIFTING") : TEXT("DEPARTING");
	}
	if (FlightStick.Climb > .46) { return TEXT("PULLING UP"); }
	if (Mode == EMode::Retire) { return TEXT("WITHDRAWING"); }
	if (Mode == EMode::Evade || bDodging) { return DodgeCue(); }
	if (bWaiting && Mode == EMode::Attack) { return TEXT("HANGING BACK"); }
	if (Mode == EMode::Break) { return TEXT("BREAKING AWAY"); }
	if (FlightStick.BankRad > .43) { return TEXT("RIGHT BANK"); }
	if (FlightStick.BankRad < -.43) { return TEXT("LEFT BANK"); }
	if (Prey.IsValid())
	{
		const FVector Gap = Prey->GetActorLocation() - GetActorLocation();
		const double Closing = FVector::DotProduct(VelocityCm - PreyVelocity, Gap.GetSafeNormal());
		if (Closing > 3500.) { return TEXT("CLOSING"); }
		if (Closing < -3500.) { return TEXT("OPENING"); }
		return TEXT("TRACKING");
	}
	return TEXT("PATROL");
}

