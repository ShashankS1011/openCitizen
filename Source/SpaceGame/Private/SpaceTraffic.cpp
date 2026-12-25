#include "SpaceTraffic.h"

#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceFighterSeat.h"
#include "SpaceMetaHuman.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShipErgonomicAnim.h"
#include "SpaceShipSystems.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceWyvernLift.h"

namespace
{
	FString HullPackage(const UStaticMeshComponent& Hull) { return Hull.GetStaticMesh() ? Hull.GetStaticMesh()->GetOutermost()->GetName() : FString(); }

	/** Resolves an ambient visitor class ID, upgrading legacy base IDs (wyvern/shrike/halcyon) to their
	 *  bespoke V7 hero hull when available on disk, and stepping down if the hull would overhang a tight pad. */
	FString ResolveVisitorClassId(const FString& RequestedId, const double PadSizeM)
	{
		const auto TryResolveMesh = [](const FString& CandidateId, FString& OutObjPath) -> bool
		{
			return SpaceShips::Has(CandidateId)
				&& SpaceShips::ResolveHullStaticMeshObjectPath(SpaceShips::Class(CandidateId), OutObjPath);
		};

		const FString Lower = RequestedId.ToLower();
		FString ChosenId;
		FString ProbePath;

		// Prefer the requested V7/V6 class if explicitly asked, otherwise upgrade legacy base IDs to V7 -> V6 -> legacy.
		if (Lower.EndsWith(TEXT("_v7")) || Lower.EndsWith(TEXT("_v6")))
		{
			if (TryResolveMesh(Lower, ProbePath))
			{
				ChosenId = Lower;
			}
		}
		else if (!Lower.IsEmpty())
		{
			const FString V7Id = Lower + TEXT("_v7");
			const FString V6Id = Lower + TEXT("_v6");
			if (TryResolveMesh(V7Id, ProbePath))
			{
				ChosenId = V7Id;
			}
			else if (TryResolveMesh(V6Id, ProbePath))
			{
				ChosenId = V6Id;
			}
			else if (TryResolveMesh(Lower, ProbePath))
			{
				ChosenId = Lower;
			}
		}

		if (ChosenId.IsEmpty())
		{
			for (const TCHAR* Fallback : {TEXT("wyvern_v7"), TEXT("wyvern_v6"), TEXT("wyvern")})
			{
				if (TryResolveMesh(Fallback, ProbePath))
				{
					ChosenId = Fallback;
					break;
				}
			}
		}
		if (ChosenId.IsEmpty())
		{
			ChosenId = SpaceShips::Has(Lower) ? Lower : FString(TEXT("wyvern"));
		}

		// Pad-fit safety: never send an oversized visitor onto a compact pad (e.g., 22 m outpost apron or tight docking pit).
		if (PadSizeM > 0.0 && SpaceShips::Has(ChosenId))
		{
			const auto FitsPad = [PadSizeM](const FString& CandidateId) -> bool
			{
				const FSpaceShipClass& Spec = SpaceShips::Class(CandidateId);
				const double MaxSpanM = FMath::Max(Spec.HullHalfM.X, Spec.HullHalfM.Y) * 2.0;
				return MaxSpanM <= PadSizeM * 1.05;
			};
			if (!FitsPad(ChosenId))
			{
				for (const TCHAR* Smaller : {TEXT("wyvern_v7"), TEXT("shrike_v7"), TEXT("wyvern_v6"), TEXT("shrike_v6"), TEXT("shrike")})
				{
					if (TryResolveMesh(Smaller, ProbePath) && FitsPad(Smaller))
					{
						ChosenId = Smaller;
						break;
					}
				}
			}
		}
		return ChosenId;
	}

	/** Enclosed station/bay pads have a hard overhead ceiling (e.g. station.json clear_height_m = 26.6 m). */
	bool IsEnclosedPad(const ASpaceShip::FPad& Berth)
	{
		return Berth.ClearM > 0.0 && Berth.ClearM < 45.0;
	}

	/** Safe high-altitude cruise height above RestCm that clears megacity skyscrapers (Port Meridian 551 m spire)
	 *  and perimeter walls / sunken docking bays (Mos Karran 180 m clear) before vertical descent into the pad cylinder. */
	double SafeCruiseAltitudeCm(const ASpaceShip::FPad& Berth, const FVector& RestCm, const FVector& OverCm, const FVector& AwayCm)
	{
		const double OverAltCm = FMath::Max(FVector::DotProduct(OverCm - RestCm, Berth.Up), 800.0);
		if (IsEnclosedPad(Berth))
		{
			return OverAltCm;
		}
		const double EffClearM = Berth.ClearM > 0.0 ? Berth.ClearM : 120.0;
		const double FromAltCm = FVector::DotProduct(AwayCm - RestCm, Berth.Up);
		const double MinSafeCorridorCm = EffClearM >= 150.0
			? FMath::Clamp(EffClearM * 100.0 * 2.35, 24000.0, 62000.0)
			: FMath::Max(OverAltCm + 6000.0, EffClearM * 100.0 * 1.3);
		return FMath::Max3(OverAltCm, FromAltCm, MinSafeCorridorCm);
	}
}

ASpaceVisitor::ASpaceVisitor()
{
	PrimaryActorTick.bCanEverTick = true;
	USceneComponent* Frame = CreateDefaultSubobject<USceneComponent>(TEXT("Frame"));
	Frame->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Frame);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetCollisionProfileName(TEXT("BlockAll"));
	Body->SetCanEverAffectNavigation(false);
	Body->SetupAttachment(Frame);
	// Default legacy orientation (+Y forward); updated dynamically in SetupShipVisualsAndPilot for +X-forward V6/V7 hulls.
	Body->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));

	PilotMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("CockpitPilot"));
	PilotMesh->SetMobility(EComponentMobility::Movable);
	PilotMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PilotMesh->SetCanEverAffectNavigation(false);
	PilotMesh->SetCastShadow(false);
	PilotMesh->SetCullDistance(32000.f);
	PilotMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	PilotMesh->bEnableUpdateRateOptimizations = true;
	PilotMesh->SetupAttachment(Frame);
	PilotMesh->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));

	const auto InitNavLight = [this, Frame](const TCHAR* Name, const FLinearColor& Color, const float Lumens, const float RadiusCm) -> UPointLightComponent*
	{
		UPointLightComponent* Light = CreateDefaultSubobject<UPointLightComponent>(Name);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetIntensity(Lumens);
		Light->SetLightColor(Color);
		Light->SetAttenuationRadius(RadiusCm);
		Light->SetSourceRadius(32.f);
		Light->SetCastShadows(false);
		Light->MaxDrawDistance = 90000.f;
		Light->MaxDistanceFadeRange = 15000.f;
		Light->SetupAttachment(Frame);
		return Light;
	};
	NavPortLight = InitNavLight(TEXT("NavPortLight"), FLinearColor(1.0f, 0.14f, 0.08f), 220000.f, 1800.f);
	NavStbdLight = InitNavLight(TEXT("NavStbdLight"), FLinearColor(0.12f, 1.0f, 0.32f), 220000.f, 1800.f);
	EngineGlowLight = InitNavLight(TEXT("EngineGlowLight"), FLinearColor(0.32f, 0.76f, 1.0f), 850000.f, 3400.f);
}

void ASpaceVisitor::SetupShipVisualsAndPilot(const FSpaceShipClass& Kind, const ESpaceFaction Side)
{
	FString ResolvedHullObjPath;
	if (!SpaceShips::ResolveHullStaticMeshObjectPath(Kind, ResolvedHullObjPath))
	{
		ResolvedHullObjPath = Kind.Mesh + TEXT(".") + FPaths::GetBaseFilename(Kind.Mesh);
	}
	const FString ResolvedPkgPath = FPackageName::ObjectPathToPackageName(ResolvedHullObjPath);
	const bool bModernArtShip = ResolvedPkgPath.StartsWith(TEXT("/Game/Art/Ships/"));
	Body->SetStaticMesh(FSpaceShipExterior::ResolveHull(ResolvedHullObjPath));
	// V7/V6/V5 GLBs imported via UE 5.8 Interchange align +X forward; legacy /Game/Ships/ exports align +Y forward.
	Body->SetRelativeRotation(bModernArtShip ? FRotator::ZeroRotator : FRotator(0.0, -90.0, 0.0));
	Body->EmptyOverrideMaterials();
	Exterior.Build(*Body, Kind, ResolvedPkgPath, Side, true, !bCorridorMode);
	Gear = 0.0;
	LandingStruts = spaceflight::Suspension();
	GearM = Kind.GearM;
	CockpitSeatM = Kind.SeatM;
	Called = FString::Printf(TEXT("%s %s"), Side < ESpaceFaction::Count ? FSpaceFactions::Info(Side).Short : TEXT("free"), *Kind.Name);

	// Preserve native AAA multi-slot PBR materials on V7/V6/V5 hulls; only paint legacy clay /Game/Ships/ hulls.
	static const FLinearColor Hulls[] = {FLinearColor(0.10f, 0.14f, 0.22f), FLinearColor(0.40f, 0.40f, 0.38f), FLinearColor(0.15f, 0.21f, 0.11f), FLinearColor(0.20f, 0.13f, 0.09f),
		FLinearColor(0.035f, 0.03f, 0.032f)};
	static const FLinearColor Accents[] = {FLinearColor(0.08f, 0.3f, 0.85f), FLinearColor(0.8f, 0.55f, 0.04f), FLinearColor(0.55f, 0.48f, 0.18f), FLinearColor(0.75f, 0.28f, 0.04f),
		FLinearColor(0.45f, 0.012f, 0.01f)};
	if (!bModernArtShip && Side < ESpaceFaction::Count)
	{
		const int32 Colours = FMath::Clamp(static_cast<int32>(Side), 0, 4);
		UMaterialInterface* Plain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_Prop.M_Prop"));
		const auto Paint = [this, Plain](const TCHAR* Part, const FLinearColor& Colour)
		{
			const int32 Index = Body->GetMaterialIndex(FName(Part));
			if (Index != INDEX_NONE && Plain)
			{
				UMaterialInstanceDynamic* Look = UMaterialInstanceDynamic::Create(Plain, this);
				Look->SetVectorParameterValue(TEXT("Color"), Colour);
				Body->SetMaterial(Index, Look);
			}
		};
		Paint(TEXT("hull_primary"), Hulls[Colours]);
		Paint(TEXT("hull_accent"), Accents[Colours]);
	}

	// Position wingtip nav lights & rear thruster glow cleanly outside hull bounds.
	const double HalfXCm = FMath::Max(Kind.HullHalfM.X * 100.0, 600.0);
	const double HalfYCm = FMath::Max(Kind.HullHalfM.Y * 100.0, 450.0);
	const double WingZCm = FMath::Clamp(Kind.SeatM.Z * 100.0, 50.0, 400.0);
	if (NavPortLight)
	{
		NavPortLight->SetRelativeLocation(FVector(-HalfXCm * 0.15, -HalfYCm * 1.02, WingZCm));
	}
	if (NavStbdLight)
	{
		NavStbdLight->SetRelativeLocation(FVector(-HalfXCm * 0.15, HalfYCm * 1.02, WingZCm));
	}
	if (EngineGlowLight)
	{
		EngineGlowLight->SetRelativeLocation(FVector(-HalfXCm * 1.08, 0.0, WingZCm));
		EngineGlowLight->SetLightColor(Side == ESpaceFaction::Kites
			? FLinearColor(1.0f, 0.44f, 0.12f)
			: (Side == ESpaceFaction::Freeholders
				? FLinearColor(1.0f, 0.72f, 0.28f)
				: FLinearColor(0.32f, 0.78f, 1.0f)));
	}

	// Seat a visible MetaHuman pilot ergonomically inside the cockpit at Kind.SeatM (zero SitAstride!).
	if (PilotMesh)
	{
		for (USceneComponent* OldPart : PilotParts)
		{
			if (IsValid(OldPart))
			{
				OldPart->DestroyComponent();
			}
		}
		PilotParts.Reset();

		// Faction-authentic pilot uniforms: Concord -> NavalOfficer, Freeholders/Kites -> Smuggler, Guild/Combine -> Pilot
		AssignedPilotRole = (Side == ESpaceFaction::Concord)
			? FString(TEXT("officer"))
			: ((Side == ESpaceFaction::Freeholders || Side == ESpaceFaction::Kites)
				? FString(TEXT("smuggler"))
				: FString(TEXT("pilot")));
		const int32 PilotSeed = static_cast<int32>((GetUniqueID() * 2654435761u) ^ (static_cast<uint32>(Side) * 97u) ^ GetTypeHash(Kind.Name));

		TArray<USceneComponent*> AttachedParts;
		const bool bAppliedMH = SpaceMetaHuman::ApplyToCharacter(
			PilotMesh,
			this,
			AssignedPilotRole,
			PilotSeed,
			/*bHideHeadForFirstPerson=*/false,
			AttachedParts);
		for (USceneComponent* Part : AttachedParts)
		{
			PilotParts.Add(Part);
		}
		PilotMesh->SetRelativeLocation((CockpitSeatM + FVector(fighter::seat::Fits(HullPackage(*Body)) ? fighter::seat::BodyForward : 0.14, 0.0, 0.0)) * 100.0);
		PilotMesh->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
		PilotMesh->SetAnimInstanceClass(bAppliedMH ? SpaceMetaHuman::ResolveBodyAnimClass() : USpaceAnimInstance::StaticClass());
		if (USpaceAnimInstance* PilotAnim = Cast<USpaceAnimInstance>(PilotMesh->GetAnimInstance()))
		{
			PilotAnim->SeatPelvisOffsetZ = SpaceShipErgonomicConstants::SeatPelvisOffsetZCm;
		}
		UpdateCockpitPilotAnim(0.016, 4000.0, 0.0, 0.0);
		PilotMesh->TickAnimation(0.016f, false);
		PilotMesh->RefreshBoneTransforms();
	}
}

void ASpaceVisitor::UpdateCockpitPilotAnim(const double Dt, const double SpeedCmPerSec, const double BankRollRad, const double PitchRad)
{
	if (!PilotMesh)
	{
		return;
	}
	USpaceAnimInstance* PilotAnim = Cast<USpaceAnimInstance>(PilotMesh->GetAnimInstance());
	if (!PilotAnim)
	{
		return;
	}

	FVector ViewerWorldCm = GetActorLocation();
	if (const UWorld* WorldPtr = GetWorld())
	{
		if (const APlayerController* PC = WorldPtr->GetFirstPlayerController())
		{
			if (PC->PlayerCameraManager)
			{
				ViewerWorldCm = PC->PlayerCameraManager->GetCameraLocation();
			}
			else if (const APawn* P = PC->GetPawn())
			{
				ViewerWorldCm = P->GetActorLocation();
			}
		}
	}

	const FTransform ShipXf = GetActorTransform();
	const FVector SeatHipWorldCm = ShipXf.TransformPositionNoScale((CockpitSeatM + FVector(0.0, 0.0, 0.48)) * 100.0);
	const FVector LeftHandWorldCm = ShipXf.TransformPositionNoScale((CockpitSeatM + FVector(0.40, -0.28, 0.74)) * 100.0);
	const FVector RightHandWorldCm = ShipXf.TransformPositionNoScale((CockpitSeatM + FVector(0.44, 0.26, 0.76)) * 100.0);
	const FVector LookAtWorldCm = ShipXf.TransformPositionNoScale((CockpitSeatM + FVector(14.0, 0.0, 1.38)) * 100.0);

	FSpaceNpcAnimBridgeState& AnimBridge = PilotAnim->Bridge;
	AnimBridge.bMetaHumanPipelineActive = true;
	AnimBridge.PlanetUpWorld = GetActorUpVector().GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	AnimBridge.DesiredGroundVelLocalCm = FVector2D::ZeroVector;
	AnimBridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::SeatedPilotPrimary);
	AnimBridge.bInSmartObjectSlot = true;
	AnimBridge.ActiveSlotKind = SpaceNpcSlotIds::SitPilotHelm();
	AnimBridge.ContextualAnimAssetPath = TEXT("/Game/Animation/Contextual/CA_Sit_PilotHelm");
	AnimBridge.SeatHipTargetWorldCm = SeatHipWorldCm;
	AnimBridge.bHasSeatHipTarget = true;
	AnimBridge.LeftHandIKWorldCm = LeftHandWorldCm;
	AnimBridge.RightHandIKWorldCm = RightHandWorldCm;
	AnimBridge.HandIKAlpha = 1.0f;
	AnimBridge.LookAtWorldCm = LookAtWorldCm;
	AnimBridge.bHasLookAtTarget = true;
	AnimBridge.ViewerDistanceCm = static_cast<float>(FVector::Dist(SeatHipWorldCm, ViewerWorldCm));

	const FTransform StationInShipXf(FQuat::Identity, CockpitSeatM * 100.0, FVector::OneVector);
	const FTransform StationWorldXf = FSpaceShipErgonomicSolver::ComposeStationWorldTransform(ShipXf, StationInShipXf);
	FSpacePilotFlightInputs ErgoInputs;
	ErgoInputs.TimeSec = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.0f;
	ErgoInputs.Roll = FMath::Clamp(static_cast<float>(BankRollRad / 0.42), -1.0f, 1.0f);
	ErgoInputs.Pitch = FMath::Clamp(static_cast<float>(PitchRad / 0.35), -1.0f, 1.0f);
	ErgoInputs.Yaw = FMath::Clamp(ErgoInputs.Roll * 0.45f, -1.0f, 1.0f);
	ErgoInputs.Throttle = FMath::Clamp(static_cast<float>(SpeedCmPerSec / 12000.0), 0.12f, 1.0f);

	FSpaceShipErgonomicSolver ErgoSolver;
	FSpaceShipErgonomicPoseTarget ErgoPose = ErgoSolver.EvaluateWorldPose(
		ESpaceShipStationAnimMode::PilotHotas,
		ErgoInputs,
		StationWorldXf,
		static_cast<float>(Dt));
	const bool bMoulded = fighter::seat::Moulded(HullPackage(*Body));
	if (bMoulded)
	{
		fighter::seat::Match(ErgoPose, HullPackage(*Body), StationWorldXf, {});
		AnimBridge.LeftHandIKWorldCm = ErgoPose.LeftHandTarget.LocationCm;
		AnimBridge.RightHandIKWorldCm = ErgoPose.RightHandTarget.LocationCm;
	}
	PilotAnim->SetShipErgonomicPose(ErgoPose);
	PilotAnim->SeatPelvisOffsetZ = SpaceShipErgonomicConstants::SeatPelvisOffsetZCm;
	PilotAnim->LeftHandIKTargetWorld = bMoulded ? ErgoPose.LeftHandTarget.LocationCm : LeftHandWorldCm;
	PilotAnim->LeftHandIKAlpha = 1.0f;

	if (AnimBridge.ViewerDistanceCm < 4500.0f)
	{
		SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, AnimBridge, 8);
	}
}

void ASpaceVisitor::Call(const FString& ClassId, const ESpaceFaction Side, const ASpaceShip::FPad& InPad, const FVector& FromCm, const double StaySeconds)
{
	SpaceShips::LoadBuilt();
	bCorridorMode = false;
	bCorridorLoop = false;
	CorridorWaypointsCm.Reset();
	const FString EffectiveId = ResolveVisitorClassId(ClassId, InPad.SizeM);
	const FSpaceShipClass& Kind = SpaceShips::Class(SpaceShips::Has(EffectiveId) ? EffectiveId : FString(TEXT("wyvern")));
	Berth = InPad;
	StayFor = StaySeconds;
	AwayCm = FromCm;
	SetupShipVisualsAndPilot(Kind, Side);
	RestCm = Berth.CentreCm + Berth.Up * (GearM * 100.0);
	// Vertical safe hover point directly above the pad:
	// - Enclosed station hangars (ClearM < 45 m): strictly beneath roof beams (ClearM - GearM - HullHalfM.Z - 2 m).
	// - Open-air city & outpost pads: 45..180 m above pad (clears adjacent 80 m customs halls & sunken bay rims).
	double OverHeightCm = 9000.0;
	if (IsEnclosedPad(Berth))
	{
		const double SafeHeadroomM = FMath::Max(8.0, Berth.ClearM - GearM - Kind.HullHalfM.Z - 2.0);
		OverHeightCm = FMath::Min(Berth.ClearM * 0.72, SafeHeadroomM) * 100.0;
	}
	else
	{
		const double EffClearM = Berth.ClearM > 0.0 ? Berth.ClearM : 120.0;
		OverHeightCm = FMath::Clamp(EffClearM * 100.0 * 0.72, 4500.0, 18000.0);
	}
	OverCm = RestCm + Berth.Up * OverHeightCm;
	Leg = ELeg::In;
	const double CruiseAltCm = SafeCruiseAltitudeCm(Berth, RestCm, OverCm, AwayCm);
	const FVector InitialTargetCm = IsEnclosedPad(Berth) ? OverCm : (RestCm + Berth.Up * CruiseAltCm);
	const FVector Ahead = (InitialTargetCm - FromCm).GetSafeNormal(UE_SMALL_NUMBER, Berth.Nose);
	SetActorLocationAndRotation(FromCm, FRotationMatrix::MakeFromXZ(Ahead, Berth.Up).ToQuat());
	VelocityCm = Ahead * 12000.0;
	UpdateCockpitPilotAnim(0.016, 12000.0, 0.0, 0.0);
}

void ASpaceVisitor::FlyCorridor(
	const FString& ClassId,
	const ESpaceFaction Side,
	const TArray<FVector>& WaypointsCm,
	const FVector& UpDir,
	const double CruiseSpeedCmPerSec,
	const bool bLoop)
{
	if (WaypointsCm.Num() < 2)
	{
		Leg = ELeg::Gone;
		return;
	}
	SpaceShips::LoadBuilt();
	bCorridorMode = true;
	bCorridorLoop = bLoop;
	CorridorWaypointsCm = WaypointsCm;
	CorridorWaypointIdx = 1;
	CorridorUp = UpDir.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	CorridorCruiseSpeedCm = FMath::Clamp(CruiseSpeedCmPerSec, 1200.0, 24000.0);
	CurrentBankRollRad = 0.0;
	Leg = ELeg::In;

	const FString EffectiveId = ResolveVisitorClassId(ClassId, 0.0);
	const FSpaceShipClass& Kind = SpaceShips::Class(SpaceShips::Has(EffectiveId) ? EffectiveId : FString(TEXT("wyvern")));
	SetupShipVisualsAndPilot(Kind, Side);

	const FVector StartCm = CorridorWaypointsCm[0];
	const FVector Ahead = (CorridorWaypointsCm[1] - StartCm).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	SetActorLocationAndRotation(StartCm, FRotationMatrix::MakeFromXZ(Ahead, CorridorUp).ToQuat());
	VelocityCm = Ahead * CorridorCruiseSpeedCm;
	UpdateCockpitPilotAnim(0.016, CorridorCruiseSpeedCm, 0.0, 0.0);
}

void ASpaceVisitor::TickCorridor(const double Dt)
{
	if (CorridorWaypointsCm.Num() < 2 || !CorridorWaypointsCm.IsValidIndex(CorridorWaypointIdx))
	{
		Leg = ELeg::Gone;
		Destroy();
		return;
	}
	const FVector Here = GetActorLocation();
	FVector Target = CorridorWaypointsCm[CorridorWaypointIdx];
	if (FVector::Dist(Here, Target) < FMath::Max(1800.0, CorridorCruiseSpeedCm * 0.45))
	{
		++CorridorWaypointIdx;
		if (CorridorWaypointIdx >= CorridorWaypointsCm.Num())
		{
			if (bCorridorLoop)
			{
				CorridorWaypointIdx = 0;
			}
			else
			{
				Leg = ELeg::Gone;
				Destroy();
				return;
			}
		}
		Target = CorridorWaypointsCm[CorridorWaypointIdx];
	}

	const FVector WantDir = (Target - Here).GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
	const FVector WantVel = WantDir * CorridorCruiseSpeedCm;
	const FVector PrevVel = VelocityCm;
	VelocityCm += (WantVel - VelocityCm) * FMath::Min(1.0, 1.45 * Dt);
	const FVector NextCm = Here + VelocityCm * Dt;

	const FVector Nose = VelocityCm.GetSafeNormal(UE_SMALL_NUMBER, WantDir);
	const FVector RightDir = FVector::CrossProduct(CorridorUp, Nose).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	const FVector AccelCm = (VelocityCm - PrevVel) / FMath::Max(Dt, 1e-4);
	const double LatAccel = FVector::DotProduct(AccelCm, RightDir);
	const double TargetBankRad = FMath::Clamp(LatAccel / 4500.0, -0.38, 0.38);
	CurrentBankRollRad = FMath::FInterpTo(CurrentBankRollRad, TargetBankRad, Dt, 3.0);

	const FVector BankedUp = (CorridorUp * FMath::Cos(CurrentBankRollRad) + RightDir * FMath::Sin(CurrentBankRollRad)).GetSafeNormal(UE_SMALL_NUMBER, CorridorUp);
	const FQuat Now = GetActorQuat();
	const FQuat Wanted = FRotationMatrix::MakeFromXZ(Nose, BankedUp).ToQuat();
	SetActorLocationAndRotation(NextCm, FQuat::Slerp(Now, Wanted, FMath::Min(1.0, 2.2 * Dt)).GetNormalized());

	const double PitchRad = FMath::Asin(FMath::Clamp(FVector::DotProduct(Nose, CorridorUp), -0.95, 0.95));
	UpdateCockpitPilotAnim(Dt, VelocityCm.Size(), CurrentBankRollRad, PitchRad);
}

void ASpaceVisitor::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// Clamp Dt against shader-compile or streaming hitches so approaching ships never tunnel beneath a pad.
	const double Dt = FMath::Clamp(static_cast<double>(DeltaSeconds), 0.0, 0.1);
	if (Dt <= 0.0)
	{
		return;
	}
	if (bCorridorMode)
	{
		TickCorridor(Dt);
		return;
	}
	const FVector Here = GetActorLocation();
	const bool bEnclosed = IsEnclosedPad(Berth);
	const double CruiseAltCm = SafeCruiseAltitudeCm(Berth, RestCm, OverCm, AwayCm);
	const FVector CruiseOverCm = RestCm + Berth.Up * CruiseAltCm;
	// Extend the gear during the approach into the pad cylinder. Keep it
	// down until the feet have cleared the deck on the way out.
	const bool bApproach = Leg == ELeg::Over || Leg == ELeg::Lower || Leg == ELeg::Down
		|| (Leg == ELeg::In && FVector::DistSquared(Here, RestCm) < FMath::Square(12500.0))
		|| (Leg == ELeg::Lift && FVector::DotProduct(Here - RestCm, Berth.Up) < 1000.0);
	Gear = FMath::FInterpConstantTo(Gear, bApproach ? 1.0 : 0.0, Dt, 0.39);
	if (Leg == ELeg::Down && Exterior.HasMovingParts() && (LandingStruts.StrokeM > 0.0 || LandingStruts.VelocityMps != 0.0))
	{
		LandingStruts.Settle(Dt);
		SetActorLocation(RestCm - Berth.Up * (LandingStruts.StrokeM * 100.0));
	}
	Exterior.Contact(*this,nullptr,Dt,Gear,0.,LandingStruts.StrokeM,Leg==ELeg::Down,
		FVector::DotProduct(GetActorLocation()-RestCm,Berth.Up)*.01);
	const auto UpdateLift = [this, Dt]()
	{
		if (auto* Lift = Exterior.LiftDrives())
		{
			FSpaceWyvernLift::FCommand Drives;
			Drives.Height = GearM + FVector::DotProduct(GetActorLocation()-RestCm, Berth.Up)*.01;
			Drives.VelocityCm = VelocityCm;
			Drives.Gear = Gear;
			Drives.bLanded = Leg==ELeg::Down;
			Drives.bReady = StayFor<.8;
			Drives.MainDrive = Drives.bLanded ? .0 : FMath::Clamp(FVector::DotProduct(GetActorForwardVector(),VelocityCm)/30000.,.0,.87);
			Drives.bDeck = true;
			Lift->Tick(Dt, Drives);
		}
	};
	FVector Goal = Here;
	double Top = 0.0;
	FVector Nose = GetActorForwardVector();
	switch (Leg)
	{
	case ELeg::In:
		// High-altitude horizontal cruise above skyscrapers & perimeter walls to directly over the pad's clear column.
		Goal = bEnclosed ? OverCm : CruiseOverCm;
		{
			const FVector Delta = Goal - Here;
			const double Dist = Delta.Size();
			const double AltDiff = FMath::Abs(FVector::DotProduct(Delta, Berth.Up));
			const double HorizDist = (Delta - Berth.Up * FVector::DotProduct(Delta, Berth.Up)).Size();
			Top = FMath::Clamp(Dist * 0.45, 1200.0, 24000.0);
			if (bEnclosed)
			{
				if (Dist < 250.0)
				{
					Leg = ELeg::Lower;
				}
			}
			else if (Dist < 1800.0 || (HorizDist < 1200.0 && AltDiff < 3500.0))
			{
				Leg = ELeg::Over;
			}
		}
		break;
	case ELeg::Over:
		// Vertical descent inside the clear airspace cylinder above the pad down to OverCm, swinging onto pad heading.
		Goal = OverCm;
		Nose = Berth.Nose;
		{
			const FVector Delta = OverCm - Here;
			const double Dist = Delta.Size();
			const double AboveOver = FVector::DotProduct(Here - OverCm, Berth.Up);
			const double HorizDist = (Delta - Berth.Up * FVector::DotProduct(Delta, Berth.Up)).Size();
			Top = FMath::Clamp(Dist * 0.65, 1200.0, 5500.0);
			if (Dist < 450.0 || (AboveOver <= 300.0 && HorizDist < 600.0))
			{
				Leg = ELeg::Lower;
			}
		}
		break;
	case ELeg::Lower:
		// Straight down, gently, coming round to the pad's own heading.
		Goal = RestCm;
		Top = FMath::Clamp(FVector::Dist(Here, RestCm) * 0.55, 120.0, 1800.0);
		Nose = Berth.Nose;
		{
			const FVector Delta = RestCm - Here;
			const double Dist = Delta.Size();
			const double AboveRest = FVector::DotProduct(Here - RestCm, Berth.Up);
			const double HorizDist = (Delta - Berth.Up * FVector::DotProduct(Delta, Berth.Up)).Size();
			if (Dist < 12.0 || (AboveRest <= 6.0 && HorizDist < 80.0))
			{
				Leg = ELeg::Down;
				LandingStruts.Contact(-FVector::DotProduct(VelocityCm, Berth.Up) * .01);
				VelocityCm = FVector::ZeroVector;
				SetActorLocationAndRotation(RestCm, FRotationMatrix::MakeFromXZ(Berth.Nose, Berth.Up).ToQuat());
			}
		}
		break;
	case ELeg::Down:
		StayFor -= Dt;
		Nose = Berth.Nose;
		if (StayFor <= 0.0)
		{
			Leg = ELeg::Lift;
		}
		break;
	case ELeg::Lift:
		Goal = OverCm;
		Top = FMath::Clamp(FVector::Dist(Here, RestCm) * 0.55 + 180.0, 180.0, bEnclosed ? 1200.0 : 3200.0);
		Nose = Berth.Nose;
		if (FVector::Dist(Here, OverCm) < 350.0 || FVector::DotProduct(Here - OverCm, Berth.Up) >= 0.0)
		{
			Leg = ELeg::Out;
		}
		break;
	case ELeg::Out:
		// Clear surrounding towers/walls vertically before accelerating away (or exit low past enclosed hangar beams).
		{
			const double AltAboveRest = FVector::DotProduct(Here - RestCm, Berth.Up);
			const FVector FinalGoal = AwayCm + Berth.Up * FMath::Max(60000.0, CruiseAltCm);
			if (!bEnclosed && AltAboveRest < CruiseAltCm - 3000.0)
			{
				Goal = CruiseOverCm;
				Top = FMath::Clamp(FVector::Dist(Here, CruiseOverCm) * 0.6 + 1500.0, 1800.0, 6500.0);
				Nose = Berth.Nose;
			}
			else if (bEnclosed && FVector::Dist(Here, OverCm) < 15000.0)
			{
				const FVector ExitDir = ((AwayCm - OverCm) - Berth.Up * FVector::DotProduct(AwayCm - OverCm, Berth.Up)).GetSafeNormal(UE_SMALL_NUMBER, Berth.Nose);
				Goal = OverCm + ExitDir * 22000.0;
				Top = FMath::Min(VelocityCm.Size() + 2200.0 * Dt + 400.0, 9000.0);
			}
			else
			{
				Goal = FinalGoal;
				Top = FMath::Min(VelocityCm.Size() + 3500.0 * Dt + 400.0, 30000.0);
			}
			if (FVector::Dist(Here, FinalGoal) < 4000.0 || FVector::Dist(Here, OverCm) > 650000.0)
			{
				Leg = ELeg::Gone;
				Destroy();
				return;
			}
		}
		break;
	default:
		return;
	}
	if (Leg == ELeg::Down)
	{
		UpdateLift();
		UpdateCockpitPilotAnim(Dt, 0.0, 0.0, 0.0);
		return;
	}
	const FVector Want = (Goal - Here).GetSafeNormal() * Top;
	const double BlendRate = (Leg == ELeg::Over || Leg == ELeg::Lower) ? 2.6 : 1.8;
	VelocityCm += (Want - VelocityCm) * FMath::Min(1.0, BlendRate * Dt);
	FVector NextCm = Here + VelocityCm * Dt;
	if (Leg == ELeg::Lower)
	{
		const FVector NextDelta = NextCm - RestCm;
		const double NextAlt = FVector::DotProduct(NextDelta, Berth.Up);
		const double NextHoriz = (NextDelta - Berth.Up * NextAlt).Size();
		if (NextAlt <= 0.0 && NextHoriz < 250.0)
		{
			Leg = ELeg::Down;
			LandingStruts.Contact(-FVector::DotProduct(VelocityCm, Berth.Up) * .01);
			VelocityCm = FVector::ZeroVector;
			SetActorLocationAndRotation(RestCm, FRotationMatrix::MakeFromXZ(Berth.Nose, Berth.Up).ToQuat());
			UpdateLift();
			return;
		}
	}
	// Where it is going is where its nose points, unless descending/lifting vertically over a pad.
	const bool bVerticalClimbOut = (Leg == ELeg::Out && !bEnclosed && FVector::DotProduct(Here - RestCm, Berth.Up) < CruiseAltCm - 3000.0);
	if (Leg == ELeg::In || (Leg == ELeg::Out && !bVerticalClimbOut))
	{
		Nose = VelocityCm.GetSafeNormal(UE_SMALL_NUMBER, Nose);
	}
	const bool bAllowPitch = (Leg == ELeg::In || (Leg == ELeg::Out && !bVerticalClimbOut));
	Nose = (Nose - Berth.Up * FVector::DotProduct(Nose, Berth.Up) * (bAllowPitch ? 0.6 : 1.0)).GetSafeNormal(UE_SMALL_NUMBER, Berth.Nose);
	const FQuat Now = GetActorQuat();
	const FQuat Wanted = FRotationMatrix::MakeFromXZ(Nose, Berth.Up).ToQuat();
	SetActorLocationAndRotation(NextCm, FQuat::Slerp(Now, Wanted, FMath::Min(1.0, 1.8 * Dt)).GetNormalized());
	UpdateLift();
	const double PitchRad = FMath::Asin(FMath::Clamp(FVector::DotProduct(Nose, Berth.Up), -0.95, 0.95));
	UpdateCockpitPilotAnim(Dt, VelocityCm.Size(), 0.0, PitchRad);
}
