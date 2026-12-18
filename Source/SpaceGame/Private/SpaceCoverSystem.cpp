#include "SpaceCoverSystem.h"

#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "SpaceAnimInstance.h"
#include "SpaceSmartObjectRegistry.h"

namespace
{
	constexpr double SpaceCoverEpsilon = 1.0e-4;
	constexpr float CoverPeekBlendRate = 7.5f;
	constexpr float CoverCrouchBlendRate = 8.0f;
	constexpr float CoverBlindFireBlendRate = 7.0f;
	constexpr float VaultDurationSec = 0.65f;
	constexpr float VaultForwardOvershootCm = 45.0f;

	FVector SafeUp(const FVector& InUp)
	{
		return InUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	}

	FVector SafeTangentNormal(const FVector& InVec, const FVector& InUp, const FVector& Fallback)
	{
		const FVector Up = SafeUp(InUp);
		const FVector Projected = InVec - Up * FVector::DotProduct(InVec, Up);
		return Projected.GetSafeNormal(UE_SMALL_NUMBER, Fallback);
	}

	FVector ComputeEdgeRight(const FVector& InWallNormal, const FVector& InUp)
	{
		const FVector Up = SafeUp(InUp);
		const FVector Normal = SafeTangentNormal(InWallNormal, Up, FVector::ForwardVector);
		// UE left-handed coordinates: +X Forward, +Y Right, +Z Up => Right = Cross(Up, Forward)
		return FVector::CrossProduct(Up, Normal).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	}

	bool IsSegmentPassingTooCloseToThreat(
		const FVector& FromCm,
		const FVector& ToCm,
		const FVector& ThreatCm,
		const FVector& UpVector,
		float MinClearanceCm)
	{
		const FVector Up = SafeUp(UpVector);
		const FVector A = FromCm - Up * FVector::DotProduct(FromCm, Up);
		const FVector B = ToCm - Up * FVector::DotProduct(ToCm, Up);
		const FVector T = ThreatCm - Up * FVector::DotProduct(ThreatCm, Up);
		const FVector AB = B - A;
		const double LenSq = AB.SizeSquared();
		if (LenSq <= SpaceCoverEpsilon)
		{
			return false;
		}
		const double Proj = FMath::Clamp(FVector::DotProduct(T - A, AB) / LenSq, 0.0, 1.0);
		const FVector Closest = A + AB * Proj;
		return FVector::DistSquared(Closest, T) < static_cast<double>(MinClearanceCm * MinClearanceCm);
	}

	float MoveTowardsFloat(float Current, float Target, float MaxDelta)
	{
		const float Diff = Target - Current;
		if (FMath::Abs(Diff) <= MaxDelta)
		{
			return Target;
		}
		return Current + FMath::Sign(Diff) * MaxDelta;
	}
}

// ============================================================================
// FSpaceCoverEdge
// ============================================================================

FVector FSpaceCoverEdge::GetRightDir() const
{
	return ComputeEdgeRight(WallNormal, UpVector);
}

FVector FSpaceCoverEdge::GetSurfacePointAtAlpha(float Alpha01) const
{
	const float ClampedAlpha = FMath::Clamp(Alpha01, 0.0f, 1.0f);
	return FMath::Lerp(StartWorldCm, EndWorldCm, static_cast<double>(ClampedAlpha));
}

FVector FSpaceCoverEdge::GetStandPointAtAlpha(float Alpha01, float BackOffsetCm) const
{
	const FVector Up = SafeUp(UpVector);
	const FVector Normal = SafeTangentNormal(WallNormal, Up, FVector::ForwardVector);
	return GetSurfacePointAtAlpha(Alpha01) - Normal * static_cast<double>(BackOffsetCm);
}

// ============================================================================
// FSpaceCoverSmartPropDescriptor
// ============================================================================

FSpaceCoverSmartPropDescriptor FSpaceCoverSmartPropDescriptor::MakeDeployableBarricadeDescriptor()
{
	FSpaceCoverSmartPropDescriptor Desc;
	Desc.PropId = FName(TEXT("mkh_deployable_cover_barricade"));
	Desc.LocalBoundsMinM = FVector(-1.20, -0.30, 0.0);
	Desc.LocalBoundsMaxM = FVector(1.20, 0.30, 1.10);
	Desc.EffectiveHeightM = 1.10f; // Inside [0.95..1.15 m] canonical barricade low-cover band
	Desc.LocalWallNormal = FVector(0.0, 1.0, 0.0);
	Desc.bDoubleSided = true;
	Desc.bHasLeftCorner = true;
	Desc.bHasRightCorner = true;
	Desc.bCanVaultOver = true;
	return Desc;
}

FSpaceCoverSmartPropDescriptor FSpaceCoverSmartPropDescriptor::MakeBoothDividerDescriptor()
{
	FSpaceCoverSmartPropDescriptor Desc;
	Desc.PropId = FName(TEXT("mkf_padded_booth_table_4m"));
	Desc.LocalBoundsMinM = FVector(-1.55, -0.82, 0.0);
	Desc.LocalBoundsMaxM = FVector(1.55, 0.98, 1.34);
	Desc.EffectiveHeightM = 1.15f;
	Desc.LocalWallNormal = FVector(0.0, 1.0, 0.0);
	Desc.bDoubleSided = true;
	Desc.bHasLeftCorner = true;
	Desc.bHasRightCorner = true;
	Desc.bCanVaultOver = false;
	return Desc;
}

FSpaceCoverSmartPropDescriptor FSpaceCoverSmartPropDescriptor::MakeTacticalConsoleDescriptor()
{
	FSpaceCoverSmartPropDescriptor Desc;
	Desc.PropId = FName(TEXT("mk_int_tactical_console"));
	Desc.LocalBoundsMinM = FVector(-1.11, -0.48, 0.0);
	Desc.LocalBoundsMaxM = FVector(1.11, 0.525, 1.05);
	Desc.EffectiveHeightM = 1.05f;
	Desc.LocalWallNormal = FVector(0.0, 1.0, 0.0);
	Desc.bDoubleSided = true;
	Desc.bHasLeftCorner = true;
	Desc.bHasRightCorner = true;
	Desc.bCanVaultOver = false;
	return Desc;
}

FSpaceCoverSmartPropDescriptor FSpaceCoverSmartPropDescriptor::MakeShipBulkheadDescriptor()
{
	FSpaceCoverSmartPropDescriptor Desc;
	Desc.PropId = FName(TEXT("aw_int_armored_blast_bulkhead_4m"));
	Desc.LocalBoundsMinM = FVector(-0.457, -2.28, 0.0);
	Desc.LocalBoundsMaxM = FVector(0.457, 2.28, 3.30);
	Desc.EffectiveHeightM = 3.30f; // >= 1.65 m canonical high cover
	Desc.LocalWallNormal = FVector(1.0, 0.0, 0.0);
	Desc.bDoubleSided = true;
	Desc.bHasLeftCorner = true;
	Desc.bHasRightCorner = true;
	Desc.bCanVaultOver = false;
	return Desc;
}

// ============================================================================
// FSpaceCoverQueryParams / FSpaceDivisionCoverInput Constructors
// ============================================================================

FSpaceCoverQueryParams::FSpaceCoverQueryParams()
	: WeaponStance(ESpaceStance::Rifle)
{
}

FSpaceDivisionCoverInput::FSpaceDivisionCoverInput()
	: WeaponStance(ESpaceStance::Rifle)
{
}

// ============================================================================
// FSpaceCoverQuery — Pure Static Geometry, Concealment & Scoring Helpers
// ============================================================================

void FSpaceCoverQuery::Reset()
{
	Edges.Reset();
	Slots.Reset();
	EdgeToSlotIds.Reset();
	NextEdgeId = 1;
	NextSlotId = 1;
	NextClaimHandle = 1;
}

ESpaceCoverHeight FSpaceCoverQuery::ClassifyCoverHeight(float HeightCm)
{
	if (HeightCm >= SpaceCoverConstants::HighCoverMinHeightCm)
	{
		return ESpaceCoverHeight::High;
	}
	if (HeightCm >= SpaceCoverConstants::LowCoverMinHeightCm)
	{
		return ESpaceCoverHeight::Low;
	}
	return ESpaceCoverHeight::None;
}

FVector FSpaceCoverQuery::ProjectOntoTangentPlane(const FVector& Vector, const FVector& UpVector)
{
	const FVector Up = SafeUp(UpVector);
	return Vector - Up * FVector::DotProduct(Vector, Up);
}

bool FSpaceCoverQuery::IsConcealedFromThreat(
	const FVector& SlotStandCm,
	const FVector& WallNormal,
	const FVector& ThreatCm,
	const FVector& UpVector,
	float& OutConcealmentDot)
{
	const FVector Up = SafeUp(UpVector);
	const FVector Normal = SafeTangentNormal(WallNormal, Up, FVector::ZeroVector);
	const FVector ToThreat = ProjectOntoTangentPlane(ThreatCm - SlotStandCm, Up);
	if (Normal.IsNearlyZero() || ToThreat.IsNearlyZero())
	{
		OutConcealmentDot = 0.0f;
		return false;
	}

	const FVector DirToThreat = ToThreat.GetSafeNormal();
	OutConcealmentDot = static_cast<float>(FVector::DotProduct(Normal, DirToThreat));
	return OutConcealmentDot > SpaceCoverConstants::ConcealmentDotMin;
}

bool FSpaceCoverQuery::IsFlankedByThreat(
	const FVector& SlotStandCm,
	const FVector& WallNormal,
	const FVector& ThreatCm,
	const FVector& UpVector,
	float& OutConcealmentDot)
{
	const FVector Up = SafeUp(UpVector);
	const FVector Normal = SafeTangentNormal(WallNormal, Up, FVector::ZeroVector);
	const FVector ToThreat = ProjectOntoTangentPlane(ThreatCm - SlotStandCm, Up);
	if (Normal.IsNearlyZero() || ToThreat.IsNearlyZero())
	{
		OutConcealmentDot = 0.0f;
		return true;
	}

	const FVector DirToThreat = ToThreat.GetSafeNormal();
	OutConcealmentDot = static_cast<float>(FVector::DotProduct(Normal, DirToThreat));
	return OutConcealmentDot < SpaceCoverConstants::FlankedDotThreshold;
}

float FSpaceCoverQuery::ComputeOptimalRangeScore(float DistToThreatCm, ESpaceStance WeaponStance)
{
	float MinOpt = SpaceCoverConstants::RifleOptimalMinRangeCm;
	float Pref = SpaceCoverConstants::RiflePreferredRangeCm;
	float MaxOpt = SpaceCoverConstants::RifleOptimalMaxRangeCm;

	switch (WeaponStance)
	{
	case ESpaceStance::Pistol:
		MinOpt = SpaceCoverConstants::PistolOptimalMinRangeCm;
		Pref = SpaceCoverConstants::PistolPreferredRangeCm;
		MaxOpt = SpaceCoverConstants::PistolOptimalMaxRangeCm;
		break;
	case ESpaceStance::Unarmed:
		MinOpt = SpaceCoverConstants::UnarmedOptimalMinRangeCm;
		Pref = SpaceCoverConstants::UnarmedPreferredRangeCm;
		MaxOpt = SpaceCoverConstants::UnarmedOptimalMaxRangeCm;
		break;
	case ESpaceStance::Rifle:
	default:
		break;
	}

	if (DistToThreatCm <= 1.0f)
	{
		return 0.0f;
	}

	if (DistToThreatCm >= MinOpt && DistToThreatCm <= MaxOpt)
	{
		// Inside optimal band: smooth peak (1.0) at Pref, >= 0.72 at band edges.
		const float HalfSpan = FMath::Max(1.0f, (DistToThreatCm < Pref) ? (Pref - MinOpt) : (MaxOpt - Pref));
		const float NormErr = FMath::Clamp(FMath::Abs(DistToThreatCm - Pref) / HalfSpan, 0.0f, 1.0f);
		return 1.0f - 0.28f * NormErr;
	}

	if (DistToThreatCm < MinOpt)
	{
		// Too close for weapon class (e.g., rifle inside 9 m or pistol at point-blank).
		return FMath::Clamp((DistToThreatCm / FMath::Max(1.0f, MinOpt)) * 0.72f, 0.05f, 0.72f);
	}

	// Beyond max optimal range: smooth falloff over another MaxOpt distance.
	const float Excess = DistToThreatCm - MaxOpt;
	const float FalloffSpan = FMath::Max(600.0f, MaxOpt);
	return FMath::Clamp(0.72f * (1.0f - Excess / FalloffSpan), 0.0f, 0.72f);
}

float FSpaceCoverQuery::ComputeFlankAngleBonus(
	const FVector& SlotStandCm,
	const FVector& ThreatCm,
	const FVector& ThreatForwardDir,
	const FVector& UpVector)
{
	const FVector Up = SafeUp(UpVector);
	const FVector ThreatFwd = SafeTangentNormal(ThreatForwardDir, Up, FVector::ZeroVector);
	const FVector FromThreatToSlot = ProjectOntoTangentPlane(SlotStandCm - ThreatCm, Up);
	if (ThreatFwd.IsNearlyZero() || FromThreatToSlot.IsNearlyZero())
	{
		return 0.0f;
	}

	const FVector DirFromThreat = FromThreatToSlot.GetSafeNormal();
	const double CosAngle = FMath::Clamp(FVector::DotProduct(ThreatFwd, DirFromThreat), -1.0, 1.0);
	const float AngleDeg = static_cast<float>(FMath::RadiansToDegrees(FMath::Acos(CosAngle)));

	// Flanking sweet spot: 35..85 deg off threat forward (peaking around 65 deg), with partial value up to 120 deg.
	if (AngleDeg >= SpaceCoverConstants::FlankAngleOptimalMinDeg && AngleDeg <= SpaceCoverConstants::FlankAngleOptimalMaxDeg)
	{
		const float PeakDeg = 65.0f;
		const float Span = (AngleDeg < PeakDeg)
			? (PeakDeg - SpaceCoverConstants::FlankAngleOptimalMinDeg)
			: (SpaceCoverConstants::FlankAngleOptimalMaxDeg - PeakDeg);
		const float Delta = FMath::Abs(AngleDeg - PeakDeg) / FMath::Max(1.0f, Span);
		return 1.0f - 0.25f * FMath::Clamp(Delta, 0.0f, 1.0f);
	}
	if (AngleDeg > SpaceCoverConstants::FlankAngleOptimalMaxDeg && AngleDeg <= 130.0f)
	{
		const float T = (AngleDeg - SpaceCoverConstants::FlankAngleOptimalMaxDeg) / (130.0f - SpaceCoverConstants::FlankAngleOptimalMaxDeg);
		return FMath::Lerp(0.75f, 0.35f, FMath::Clamp(T, 0.0f, 1.0f));
	}
	if (AngleDeg < SpaceCoverConstants::FlankAngleOptimalMinDeg)
	{
		return FMath::Clamp((AngleDeg / SpaceCoverConstants::FlankAngleOptimalMinDeg) * 0.30f, 0.0f, 0.30f);
	}
	return 0.20f;
}

// ============================================================================
// FSpaceCoverQuery — Registration & Smart-Object Prop Extraction
// ============================================================================

int32 FSpaceCoverQuery::RegisterCoverEdge(
	const FVector& StartWorldCm,
	const FVector& EndWorldCm,
	const FVector& WallNormal,
	float HeightCm,
	bool bHasLeftCorner,
	bool bHasRightCorner,
	bool bCanVaultOver,
	FName SourcePropId,
	FName SiteKey,
	int32 BuildingId,
	const FVector& UpVector,
	bool bDynamicProbe)
{
	const ESpaceCoverHeight HeightClass = ClassifyCoverHeight(HeightCm);
	if (HeightClass == ESpaceCoverHeight::None)
	{
		return INDEX_NONE;
	}

	const FVector Up = SafeUp(UpVector);
	const FVector SafeNormal = SafeTangentNormal(WallNormal, Up, FVector::ZeroVector);
	if (SafeNormal.IsNearlyZero())
	{
		return INDEX_NONE;
	}

	const FVector Segment = EndWorldCm - StartWorldCm;
	const float EdgeLengthCm = static_cast<float>(Segment.Size());
	if (EdgeLengthCm < SpaceCoverConstants::MinCoverWidthCm)
	{
		return INDEX_NONE;
	}

	// Canonicalize Start -> End along +EdgeRightDir so Start is always Left and End is always Right.
	const FVector RightDir = ComputeEdgeRight(SafeNormal, Up);
	FVector CanonicalStart = StartWorldCm;
	FVector CanonicalEnd = EndWorldCm;
	bool CanonicalLeftCorner = bHasLeftCorner;
	bool CanonicalRightCorner = bHasRightCorner;
	if (FVector::DotProduct(Segment, RightDir) < 0.0)
	{
		CanonicalStart = EndWorldCm;
		CanonicalEnd = StartWorldCm;
		CanonicalLeftCorner = bHasRightCorner;
		CanonicalRightCorner = bHasLeftCorner;
	}

	FSpaceCoverEdge Edge;
	Edge.EdgeId = NextEdgeId++;
	Edge.StartWorldCm = CanonicalStart;
	Edge.EndWorldCm = CanonicalEnd;
	Edge.WallNormal = SafeNormal;
	Edge.UpVector = Up;
	Edge.HeightCm = HeightCm;
	Edge.CoverHeight = HeightClass;
	Edge.bHasLeftCorner = CanonicalLeftCorner;
	Edge.bHasRightCorner = CanonicalRightCorner;
	Edge.bCanVaultOver = (HeightClass == ESpaceCoverHeight::Low) && bCanVaultOver;
	Edge.bDynamicProbe = bDynamicProbe;
	Edge.SourcePropId = SourcePropId;
	Edge.SiteKey = SiteKey;
	Edge.BuildingId = BuildingId;

	Edges.Add(Edge.EdgeId, Edge);

	// Subdivide continuous cover segment into discrete claimable operator slots.
	const int32 NumSlots = FMath::Max(1, FMath::FloorToInt(EdgeLengthCm / SpaceCoverConstants::SlotSpacingCm));
	TArray<int32>& OwnedSlots = EdgeToSlotIds.FindOrAdd(Edge.EdgeId);
	OwnedSlots.Reserve(NumSlots);

	const double BackOffsetD = static_cast<double>(SpaceCoverConstants::CoverBackOffsetCm);
	const double LateralPeekD = static_cast<double>(SpaceCoverConstants::CornerPeekLateralOffsetCm);
	const double ForwardPeekD = static_cast<double>(SpaceCoverConstants::CornerPeekForwardOffsetCm);
	const double PeekEyeZCm = (HeightClass == ESpaceCoverHeight::Low)
		? static_cast<double>(HeightCm + SpaceCoverConstants::LowCoverPopUpOffsetCm)
		: static_cast<double>(SpaceCoverConstants::StandingEyeHeightCm - 18.0f);
	const double CornerEyeZCm = (HeightClass == ESpaceCoverHeight::Low)
		? static_cast<double>(FMath::Max(HeightCm - 12.0f, 80.0f))
		: static_cast<double>(SpaceCoverConstants::StandingEyeHeightCm - 18.0f);

	for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
	{
		const float Alpha01 = (NumSlots == 1)
			? 0.5f
			: ((static_cast<float>(SlotIdx) + 0.5f) / static_cast<float>(NumSlots));

		FSpaceCoverSlot Slot;
		Slot.SlotId = NextSlotId++;
		Slot.EdgeId = Edge.EdgeId;
		Slot.EdgeAlpha01 = Alpha01;
		Slot.SurfaceLocationCm = Edge.GetSurfacePointAtAlpha(Alpha01);
		Slot.StandLocationCm = Edge.GetStandPointAtAlpha(Alpha01, SpaceCoverConstants::CoverBackOffsetCm);
		Slot.WallNormal = Edge.WallNormal;
		Slot.UpVector = Edge.UpVector;
		Slot.HeightCm = Edge.HeightCm;
		Slot.CoverHeight = Edge.CoverHeight;
		Slot.bCanPeekOverTop = (HeightClass == ESpaceCoverHeight::Low);
		Slot.bCanVaultOver = Edge.bCanVaultOver;
		Slot.SourcePropId = Edge.SourcePropId;

		const float DistToLeftEndCm = Alpha01 * EdgeLengthCm;
		const float DistToRightEndCm = (1.0f - Alpha01) * EdgeLengthCm;
		Slot.bCanPeekLeftCorner = Edge.bHasLeftCorner &&
			(SlotIdx == 0 || DistToLeftEndCm <= SpaceCoverConstants::CornerDetectMarginCm + SpaceCoverConstants::SlotSpacingCm * 0.5f);
		Slot.bCanPeekRightCorner = Edge.bHasRightCorner &&
			(SlotIdx == NumSlots - 1 || DistToRightEndCm <= SpaceCoverConstants::CornerDetectMarginCm + SpaceCoverConstants::SlotSpacingCm * 0.5f);

		// Compute canonical ergonomic world-space peek targets.
		Slot.PopUpPeekWorldCm = Slot.StandLocationCm + SafeNormal * 6.0 + Up * PeekEyeZCm;
		Slot.LeftPeekWorldCm = Edge.StartWorldCm - RightDir * LateralPeekD
			- SafeNormal * (BackOffsetD - ForwardPeekD) + Up * CornerEyeZCm;
		Slot.RightPeekWorldCm = Edge.EndWorldCm + RightDir * LateralPeekD
			- SafeNormal * (BackOffsetD - ForwardPeekD) + Up * CornerEyeZCm;

		Slots.Add(Slot.SlotId, Slot);
		OwnedSlots.Add(Slot.SlotId);
	}

	return Edge.EdgeId;
}

int32 FSpaceCoverQuery::RegisterSmartObjectProp(
	const FSpaceCoverSmartPropDescriptor& PropDesc,
	const FTransform& InstanceWorldCm,
	FName SiteKey,
	int32 BuildingId)
{
	const FVector BoundsSizeM = PropDesc.LocalBoundsMaxM - PropDesc.LocalBoundsMinM;
	const float HeightM = (PropDesc.EffectiveHeightM > 0.0f)
		? PropDesc.EffectiveHeightM
		: static_cast<float>(BoundsSizeM.Z);
	const float HeightCm = HeightM * 100.0f;
	if (ClassifyCoverHeight(HeightCm) == ESpaceCoverHeight::None)
	{
		return 0;
	}

	const FVector LocalUp = FVector::UpVector;
	const FVector LocalNormal = SafeTangentNormal(PropDesc.LocalWallNormal, LocalUp, FVector(0.0, 1.0, 0.0));
	const FVector LocalRight = ComputeEdgeRight(LocalNormal, LocalUp);

	// Project local AABB onto LocalNormal and LocalRight to obtain exact face endpoints in metres.
	const FVector LocalCenterM = (PropDesc.LocalBoundsMinM + PropDesc.LocalBoundsMaxM) * 0.5;
	const FVector HalfExtentsM = BoundsSizeM * 0.5;
	const double HalfDepthM =
		FMath::Abs(LocalNormal.X) * HalfExtentsM.X +
		FMath::Abs(LocalNormal.Y) * HalfExtentsM.Y;
	const double HalfWidthM =
		FMath::Abs(LocalRight.X) * HalfExtentsM.X +
		FMath::Abs(LocalRight.Y) * HalfExtentsM.Y;
	const double BaseZM = PropDesc.LocalBoundsMinM.Z;

	auto EmitFace = [&](const FVector& FaceNormalLocal) -> int32
	{
		const FVector FaceRightLocal = ComputeEdgeRight(FaceNormalLocal, LocalUp);
		// Sheltered surface face sits on the -FaceNormalLocal side of the prop bounds.
		const FVector FaceCenterLocalCm = FVector(
			LocalCenterM.X - FaceNormalLocal.X * HalfDepthM,
			LocalCenterM.Y - FaceNormalLocal.Y * HalfDepthM,
			BaseZM) * 100.0;
		const FVector StartLocalCm = FaceCenterLocalCm - FaceRightLocal * (HalfWidthM * 100.0);
		const FVector EndLocalCm = FaceCenterLocalCm + FaceRightLocal * (HalfWidthM * 100.0);

		const FVector StartWorldCm = InstanceWorldCm.TransformPosition(StartLocalCm);
		const FVector EndWorldCm = InstanceWorldCm.TransformPosition(EndLocalCm);
		const FVector WorldNormal = InstanceWorldCm.TransformVectorNoScale(FaceNormalLocal).GetSafeNormal();
		const FVector WorldUp = InstanceWorldCm.TransformVectorNoScale(LocalUp).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);

		return RegisterCoverEdge(
			StartWorldCm,
			EndWorldCm,
			WorldNormal,
			HeightCm,
			PropDesc.bHasLeftCorner,
			PropDesc.bHasRightCorner,
			PropDesc.bCanVaultOver,
			PropDesc.PropId,
			SiteKey,
			BuildingId,
			WorldUp,
			false);
	};

	int32 RegisteredCount = 0;
	if (EmitFace(LocalNormal) != INDEX_NONE)
	{
		++RegisteredCount;
	}
	if (PropDesc.bDoubleSided)
	{
		if (EmitFace(-LocalNormal) != INDEX_NONE)
		{
			++RegisteredCount;
		}
	}
	return RegisteredCount;
}

int32 FSpaceCoverQuery::ImportFromSmartObjectRegistry(
	const FSpaceSmartObjectRegistry& Registry,
	const FString& PropKindOrAsset,
	const FTransform& InstanceWorldCm,
	FName SiteKey,
	int32 BuildingId,
	bool bModularYMirror)
{
	const FSpacePropInteractionDef* CoverDef = Registry.FindCoverPropDef(PropKindOrAsset);
	if (CoverDef == nullptr || CoverDef->Slots.Num() == 0)
	{
		return 0;
	}

	const FSpaceSmartObjectSlotDef& PrimarySlot = CoverDef->Slots[0];
	FSpaceCoverSmartPropDescriptor Desc;
	Desc.PropId = FName(*CoverDef->PartId);
	Desc.LocalBoundsMinM = CoverDef->BoundsMinM;
	Desc.LocalBoundsMaxM = CoverDef->BoundsMaxM;
	Desc.EffectiveHeightM = PrimarySlot.EffectiveCoverHeightM;
	Desc.LocalWallNormal = PrimarySlot.FacingLocal;
	Desc.bHasLeftCorner = PrimarySlot.bAllowLeftPeek;
	Desc.bHasRightCorner = PrimarySlot.bAllowRightPeek;
	Desc.bCanVaultOver = PrimarySlot.bAllowPopupFire && (PrimarySlot.EffectiveCoverHeightM <= 1.25f);
	Desc.bDoubleSided = (CoverDef->Family != TEXT("bulkhead_corner"));

	if (bModularYMirror)
	{
		const double OldMinY = Desc.LocalBoundsMinM.Y;
		const double OldMaxY = Desc.LocalBoundsMaxM.Y;
		Desc.LocalBoundsMinM.Y = -OldMaxY;
		Desc.LocalBoundsMaxM.Y = -OldMinY;
		Desc.LocalWallNormal.Y = -Desc.LocalWallNormal.Y;
	}

	return RegisterSmartObjectProp(Desc, InstanceWorldCm, SiteKey, BuildingId);
}

bool FSpaceCoverQuery::HasNearbyEquivalentEdge(
	const FVector& MidpointWorldCm,
	const FVector& WallNormal,
	float ToleranceCm,
	float MinNormalDot) const
{
	const double TolSq = static_cast<double>(ToleranceCm * ToleranceCm);
	const FVector SafeNormal = WallNormal.GetSafeNormal();
	for (const TPair<int32, FSpaceCoverEdge>& Pair : Edges)
	{
		const FSpaceCoverEdge& Existing = Pair.Value;
		if (FVector::DotProduct(Existing.WallNormal, SafeNormal) < static_cast<double>(MinNormalDot))
		{
			continue;
		}
		if (FVector::DistSquared(Existing.GetMidpointCm(), MidpointWorldCm) <= TolSq)
		{
			return true;
		}
		// Also check point-to-segment distance so overlapping probes along long walls deduplicate cleanly.
		const FVector AB = Existing.EndWorldCm - Existing.StartWorldCm;
		const double LenSq = AB.SizeSquared();
		if (LenSq > SpaceCoverEpsilon)
		{
			const double T = FMath::Clamp(FVector::DotProduct(MidpointWorldCm - Existing.StartWorldCm, AB) / LenSq, 0.0, 1.0);
			const FVector Closest = Existing.StartWorldCm + AB * T;
			if (FVector::DistSquared(Closest, MidpointWorldCm) <= TolSq)
			{
				return true;
			}
		}
	}
	return false;
}

bool FSpaceCoverQuery::UnregisterEdge(int32 EdgeId)
{
	if (!Edges.Contains(EdgeId))
	{
		return false;
	}
	if (const TArray<int32>* OwnedSlots = EdgeToSlotIds.Find(EdgeId))
	{
		for (int32 SlotId : *OwnedSlots)
		{
			Slots.Remove(SlotId);
		}
	}
	EdgeToSlotIds.Remove(EdgeId);
	Edges.Remove(EdgeId);
	return true;
}

int32 FSpaceCoverQuery::UnregisterBuilding(FName SiteKey, int32 BuildingId)
{
	TArray<int32> ToRemove;
	for (const TPair<int32, FSpaceCoverEdge>& Pair : Edges)
	{
		if (Pair.Value.SiteKey == SiteKey && Pair.Value.BuildingId == BuildingId)
		{
			ToRemove.Add(Pair.Key);
		}
	}
	for (int32 EdgeId : ToRemove)
	{
		UnregisterEdge(EdgeId);
	}
	return ToRemove.Num();
}

int32 FSpaceCoverQuery::UnregisterSite(FName SiteKey)
{
	TArray<int32> ToRemove;
	for (const TPair<int32, FSpaceCoverEdge>& Pair : Edges)
	{
		if (Pair.Value.SiteKey == SiteKey)
		{
			ToRemove.Add(Pair.Key);
		}
	}
	for (int32 EdgeId : ToRemove)
	{
		UnregisterEdge(EdgeId);
	}
	return ToRemove.Num();
}

// ============================================================================
// FSpaceCoverQuery — Tactical Cover Scoring & Selection
// ============================================================================

FSpaceCoverScoreBreakdown FSpaceCoverQuery::ScoreCoverSlot(
	const FSpaceCoverSlot& Slot,
	const FSpaceCoverQueryParams& Params) const
{
	FSpaceCoverScoreBreakdown Out;
	if (!Slot.IsValid())
	{
		return Out;
	}

	// Reject slots already occupied by someone else.
	if (Slot.IsClaimed() && !Slot.IsClaimedBy(Params.RequesterId))
	{
		return Out;
	}

	// Reject explicitly excluded slot or edge (e.g., when dashing to a different cover piece).
	if ((Params.ExcludeSlotId != INDEX_NONE && Slot.SlotId == Params.ExcludeSlotId) ||
		(Params.ExcludeEdgeId != INDEX_NONE && Slot.EdgeId == Params.ExcludeEdgeId))
	{
		return Out;
	}

	const float DistFromOriginCm = static_cast<float>(FVector::Dist(Params.SearchOriginCm, Slot.StandLocationCm));
	if (Params.MaxSearchRadiusCm > 0.0f && DistFromOriginCm > Params.MaxSearchRadiusCm)
	{
		return Out;
	}

	// 1. True ballistic concealment gate: dot(WallNormal, DirToThreat) > 0.45
	float ConcealDot = 0.0f;
	const bool bConcealed = IsConcealedFromThreat(
		Slot.StandLocationCm,
		Slot.WallNormal,
		Params.ThreatLocationCm,
		Params.UpVector,
		ConcealDot);
	Out.ConcealmentDot = ConcealDot;
	Out.bValidBallisticCover = bConcealed;
	Out.bFlanked = (ConcealDot < SpaceCoverConstants::FlankedDotThreshold);
	if (!bConcealed)
	{
		return Out;
	}

	// Concealment quality: [0.45..1.0] -> [15..45 pts]
	const float ConcealNorm = FMath::Clamp(
		(ConcealDot - SpaceCoverConstants::ConcealmentDotMin) / (1.0f - SpaceCoverConstants::ConcealmentDotMin),
		0.0f,
		1.0f);
	Out.ConcealmentScore = 15.0f + 30.0f * ConcealNorm;

	// 2. Optimal weapon engagement range score (Rifle vs Pistol vs Unarmed): [0..28 pts]
	const float DistToThreatCm = static_cast<float>(
		ProjectOntoTangentPlane(Params.ThreatLocationCm - Slot.StandLocationCm, Params.UpVector).Size());
	Out.RangeScore = 28.0f * ComputeOptimalRangeScore(DistToThreatCm, Params.WeaponStance);

	// 3. Flanking angle bonus off ThreatForwardDir: [0..22 pts] (boosted when bPreferFlanking)
	const float FlankNorm = ComputeFlankAngleBonus(
		Slot.StandLocationCm,
		Params.ThreatLocationCm,
		Params.ThreatForwardDir,
		Params.UpVector);
	Out.FlankBonusScore = (Params.bPreferFlanking ? 26.0f : 14.0f) * FlankNorm;

	// 4. Travel distance penalty from SearchOriginCm: up to -24 pts at MaxSearchRadiusCm
	const float RadiusDenom = FMath::Max(100.0f, Params.MaxSearchRadiusCm);
	Out.DistancePenalty = 24.0f * FMath::Clamp(DistFromOriginCm / RadiusDenom, 0.0f, 1.25f);

	// 5. Anti-clustering spacing penalty against occupied squad slots & explicit squadmate positions
	float ClusterPenalty = 0.0f;
	const float SoftClusterRadiusCm = SpaceCoverConstants::AntiClusterMinDistCm * 1.75f;
	auto AccumulateClusterPenalty = [&](const FVector& AllyPosCm)
	{
		const float DistAllyCm = static_cast<float>(FVector::Dist(Slot.StandLocationCm, AllyPosCm));
		if (DistAllyCm < SpaceCoverConstants::AntiClusterMinDistCm)
		{
			const float T = 1.0f - (DistAllyCm / SpaceCoverConstants::AntiClusterMinDistCm);
			ClusterPenalty += 22.0f + 28.0f * T;
		}
		else if (DistAllyCm < SoftClusterRadiusCm)
		{
			const float T = 1.0f - ((DistAllyCm - SpaceCoverConstants::AntiClusterMinDistCm) /
				FMath::Max(1.0f, SoftClusterRadiusCm - SpaceCoverConstants::AntiClusterMinDistCm));
			ClusterPenalty += 10.0f * T;
		}
	};

	for (const TPair<int32, FSpaceCoverSlot>& Pair : Slots)
	{
		const FSpaceCoverSlot& Other = Pair.Value;
		if (Other.SlotId == Slot.SlotId || !Other.IsClaimed())
		{
			continue;
		}
		if (Params.RequesterId != INDEX_NONE && Other.OccupantId == Params.RequesterId)
		{
			continue;
		}
		AccumulateClusterPenalty(Other.StandLocationCm);
	}
	for (const FVector& AllyPos : Params.SquadmatePositionsCm)
	{
		AccumulateClusterPenalty(AllyPos);
	}
	Out.ClusteringPenalty = ClusterPenalty;

	// 6. Unbroken cover-to-cover dash path verification
	bool bDashClear = true;
	if (Params.DashPathClearPredicate)
	{
		bDashClear = Params.DashPathClearPredicate(Params.SearchOriginCm, Slot.StandLocationCm);
	}
	else if (DistFromOriginCm > 50.0f)
	{
		// Pure-geometry fallback: reject dash lines running directly through the threat's point-blank bubble.
		bDashClear = !IsSegmentPassingTooCloseToThreat(
			Params.SearchOriginCm,
			Slot.StandLocationCm,
			Params.ThreatLocationCm,
			Params.UpVector,
			220.0f);
	}
	Out.bHasDashLine = bDashClear && (Params.MaxDashDistanceCm <= 0.0f || DistFromOriginCm <= Params.MaxDashDistanceCm);

	if (Params.bRequireDashPathClear && !Out.bHasDashLine)
	{
		return Out;
	}
	Out.DashPathScore = Out.bHasDashLine ? 12.0f : -14.0f;

	// 7. Cover height & peek flexibility bonus
	if (Params.bPreferHighCover && Slot.CoverHeight == ESpaceCoverHeight::High)
	{
		Out.HeightPreferenceBonus += 8.0f;
	}
	if (!Slot.HasAnyPeek())
	{
		Out.HeightPreferenceBonus -= 18.0f;
	}
	else if (Slot.bCanPeekLeftCorner || Slot.bCanPeekRightCorner)
	{
		Out.HeightPreferenceBonus += 3.0f;
	}

	Out.TotalScore =
		Out.ConcealmentScore +
		Out.RangeScore +
		Out.FlankBonusScore +
		Out.DashPathScore +
		Out.HeightPreferenceBonus -
		Out.DistancePenalty -
		Out.ClusteringPenalty;
	return Out;
}

FSpaceCoverQueryResult FSpaceCoverQuery::FindBestCover(const FSpaceCoverQueryParams& Params) const
{
	FSpaceCoverQueryResult Best;
	float BestScore = -1.0e9f;

	for (const TPair<int32, FSpaceCoverSlot>& Pair : Slots)
	{
		const FSpaceCoverSlot& Candidate = Pair.Value;
		const FSpaceCoverScoreBreakdown Score = ScoreCoverSlot(Candidate, Params);
		if (!Score.bValidBallisticCover)
		{
			continue;
		}
		if (Params.bRequireDashPathClear && !Score.bHasDashLine)
		{
			continue;
		}
		if (Score.TotalScore > BestScore ||
			(FMath::IsNearlyEqual(Score.TotalScore, BestScore, 1.0e-3f) && Candidate.SlotId < Best.Slot.SlotId))
		{
			BestScore = Score.TotalScore;
			Best.bFound = true;
			Best.Slot = Candidate;
			Best.Score = Score;
			if (const FSpaceCoverEdge* EdgePtr = Edges.Find(Candidate.EdgeId))
			{
				Best.Edge = *EdgePtr;
			}
		}
	}
	return Best;
}

bool FSpaceCoverQuery::FindAdjacentCoverForDash(
	int32 CurrentSlotId,
	const FSpaceCoverQueryParams& Params,
	FSpaceCoverQueryResult& OutTarget) const
{
	FSpaceCoverQueryParams DashParams = Params;
	DashParams.ExcludeSlotId = CurrentSlotId;
	DashParams.bRequireDashPathClear = true;
	if (DashParams.MaxDashDistanceCm > 0.0f)
	{
		DashParams.MaxSearchRadiusCm = FMath::Min(DashParams.MaxSearchRadiusCm, DashParams.MaxDashDistanceCm);
	}

	// First pass: prefer a brand-new cover edge so the combatant truly relocates between cover objects.
	if (const FSpaceCoverSlot* CurrentSlot = Slots.Find(CurrentSlotId))
	{
		FSpaceCoverQueryParams DistinctEdgeParams = DashParams;
		DistinctEdgeParams.ExcludeEdgeId = CurrentSlot->EdgeId;
		const FSpaceCoverQueryResult DistinctResult = FindBestCover(DistinctEdgeParams);
		if (DistinctResult.bFound)
		{
			OutTarget = DistinctResult;
			return true;
		}
	}

	// Fallback: allow another slot on the same long cover edge if no other cover piece is within dash range.
	const FSpaceCoverQueryResult SameEdgeFallback = FindBestCover(DashParams);
	if (SameEdgeFallback.bFound)
	{
		OutTarget = SameEdgeFallback;
		return true;
	}
	return false;
}

bool FSpaceCoverQuery::ClaimSlot(int32 SlotId, int32 OccupantId, int32& OutClaimHandle)
{
	if (OccupantId == INDEX_NONE)
	{
		return false;
	}
	FSpaceCoverSlot* Slot = Slots.Find(SlotId);
	if (Slot == nullptr)
	{
		return false;
	}
	if (Slot->IsClaimed())
	{
		if (Slot->OccupantId == OccupantId)
		{
			OutClaimHandle = Slot->ClaimHandle;
			return true;
		}
		return false;
	}

	Slot->OccupantId = OccupantId;
	Slot->ClaimHandle = NextClaimHandle++;
	OutClaimHandle = Slot->ClaimHandle;
	return true;
}

bool FSpaceCoverQuery::ReleaseSlot(int32 SlotId, int32 OccupantId)
{
	FSpaceCoverSlot* Slot = Slots.Find(SlotId);
	if (Slot == nullptr || !Slot->IsClaimed())
	{
		return false;
	}
	if (OccupantId != INDEX_NONE && Slot->OccupantId != OccupantId)
	{
		return false;
	}
	Slot->OccupantId = INDEX_NONE;
	Slot->ClaimHandle = INDEX_NONE;
	return true;
}

int32 FSpaceCoverQuery::ReleaseAllSlotsForOccupant(int32 OccupantId)
{
	if (OccupantId == INDEX_NONE)
	{
		return 0;
	}
	int32 Released = 0;
	for (TPair<int32, FSpaceCoverSlot>& Pair : Slots)
	{
		if (Pair.Value.OccupantId == OccupantId)
		{
			Pair.Value.OccupantId = INDEX_NONE;
			Pair.Value.ClaimHandle = INDEX_NONE;
			++Released;
		}
	}
	return Released;
}

bool FSpaceCoverQuery::ClaimBestCover(
	const FSpaceCoverQueryParams& Params,
	FSpaceCoverQueryResult& OutResult,
	int32& OutClaimHandle)
{
	if (Params.RequesterId == INDEX_NONE)
	{
		return false;
	}
	const FSpaceCoverQueryResult Candidate = FindBestCover(Params);
	if (!Candidate.bFound)
	{
		return false;
	}
	if (!ClaimSlot(Candidate.Slot.SlotId, Params.RequesterId, OutClaimHandle))
	{
		return false;
	}
	OutResult = Candidate;
	OutResult.Slot.OccupantId = Params.RequesterId;
	OutResult.Slot.ClaimHandle = OutClaimHandle;
	return true;
}

const FSpaceCoverEdge* FSpaceCoverQuery::FindEdge(int32 EdgeId) const
{
	return Edges.Find(EdgeId);
}

const FSpaceCoverSlot* FSpaceCoverQuery::FindSlot(int32 SlotId) const
{
	return Slots.Find(SlotId);
}

void FSpaceCoverQuery::GetSlotsForEdge(int32 EdgeId, TArray<FSpaceCoverSlot>& OutSlots) const
{
	OutSlots.Reset();
	if (const TArray<int32>* SlotIds = EdgeToSlotIds.Find(EdgeId))
	{
		OutSlots.Reserve(SlotIds->Num());
		for (int32 SlotId : *SlotIds)
		{
			if (const FSpaceCoverSlot* SlotPtr = Slots.Find(SlotId))
			{
				OutSlots.Add(*SlotPtr);
			}
		}
	}
}

int32 FSpaceCoverQuery::ClaimedSlotCount() const
{
	int32 Count = 0;
	for (const TPair<int32, FSpaceCoverSlot>& Pair : Slots)
	{
		if (Pair.Value.IsClaimed())
		{
			++Count;
		}
	}
	return Count;
}

// ============================================================================
// FSpaceDivisionCoverController — Division Tactical Cover State Machine
// ============================================================================

void FSpaceDivisionCoverController::Reset(FSpaceCoverQuery* OptionalQuery, int32 OccupantId)
{
	if (OptionalQuery != nullptr && ActiveSlotId != INDEX_NONE)
	{
		OptionalQuery->ReleaseSlot(ActiveSlotId, OccupantId);
	}
	State = ESpaceCoverState::Exposed;
	ActiveCoverHeight = ESpaceCoverHeight::None;
	FacingShoulder = ESpaceCoverFacing::RightShoulder;
	ActiveSlotId = INDEX_NONE;
	ActiveEdgeId = INDEX_NONE;
	ActiveClaimHandle = INDEX_NONE;
	CurrentEdgeAlpha01 = 0.5f;
	StateTimerSec = 0.0f;
	TimeInCurrentCoverSec = 0.0f;
	DashStartLocationCm = FVector::ZeroVector;
	DashTargetLocationCm = FVector::ZeroVector;
	DashProgress01 = 0.0f;
	VaultStartLocationCm = FVector::ZeroVector;
	VaultEndLocationCm = FVector::ZeroVector;
	VaultWallNormal = FVector::ForwardVector;
	SmoothedPeekAlpha = 0.0f;
	SmoothedCrouchAlpha = 0.0f;
	SmoothedBlindFireAlpha = 0.0f;
	CurrentAnchorLocationCm = FVector::ZeroVector;
	LastSnapshot = FSpaceCoverAnimSnapshot();
}

bool FSpaceDivisionCoverController::AssignClaimedSlot(
	int32 SlotId,
	int32 ClaimHandle,
	const FSpaceCoverQuery& Query,
	bool bStartInCoverIdle)
{
	const FSpaceCoverSlot* Slot = Query.FindSlot(SlotId);
	if (Slot == nullptr)
	{
		return false;
	}
	ActiveSlotId = Slot->SlotId;
	ActiveEdgeId = Slot->EdgeId;
	ActiveClaimHandle = ClaimHandle;
	ActiveCoverHeight = Slot->CoverHeight;
	CurrentEdgeAlpha01 = Slot->EdgeAlpha01;
	CurrentAnchorLocationCm = Slot->StandLocationCm;
	TimeInCurrentCoverSec = 0.0f;
	TransitionTo(bStartInCoverIdle ? ESpaceCoverState::CoverIdle : ESpaceCoverState::ApproachingCover);
	if (bStartInCoverIdle && ActiveCoverHeight == ESpaceCoverHeight::Low)
	{
		SmoothedCrouchAlpha = 1.0f;
	}
	return true;
}

bool FSpaceDivisionCoverController::CommandDashToSlot(
	int32 TargetSlotId,
	int32 OccupantId,
	const FVector& CurrentActorLocationCm,
	FSpaceCoverQuery& Query)
{
	if (TargetSlotId == INDEX_NONE || TargetSlotId == ActiveSlotId)
	{
		return false;
	}

	int32 NewHandle = INDEX_NONE;
	if (!Query.ClaimSlot(TargetSlotId, OccupantId, NewHandle))
	{
		return false;
	}

	const FSpaceCoverSlot* TargetSlot = Query.FindSlot(TargetSlotId);
	if (TargetSlot == nullptr)
	{
		Query.ReleaseSlot(TargetSlotId, OccupantId);
		return false;
	}

	if (ActiveSlotId != INDEX_NONE)
	{
		Query.ReleaseSlot(ActiveSlotId, OccupantId);
	}

	DashStartLocationCm = CurrentActorLocationCm;
	DashTargetLocationCm = TargetSlot->StandLocationCm;
	DashProgress01 = 0.0f;
	ActiveSlotId = TargetSlot->SlotId;
	ActiveEdgeId = TargetSlot->EdgeId;
	ActiveClaimHandle = NewHandle;
	ActiveCoverHeight = TargetSlot->CoverHeight;
	CurrentEdgeAlpha01 = TargetSlot->EdgeAlpha01;
	TimeInCurrentCoverSec = 0.0f;
	TransitionTo(ESpaceCoverState::CoverToCoverDash);
	return true;
}

void FSpaceDivisionCoverController::TransitionTo(ESpaceCoverState NewState)
{
	if (State != NewState)
	{
		State = NewState;
		StateTimerSec = 0.0f;
	}
}

void FSpaceDivisionCoverController::UpdateShoulderFacingForEdge(
	const FSpaceCoverEdge& Edge,
	const FSpaceCoverSlot& Slot,
	const FVector& ThreatLocationCm,
	bool bHasThreat)
{
	const float EdgeLenCm = Edge.GetLengthCm();
	const float DistLeftCm = CurrentEdgeAlpha01 * EdgeLenCm;
	const float DistRightCm = (1.0f - CurrentEdgeAlpha01) * EdgeLenCm;

	// Automatic shoulder flip near left or right cover corners (signature Division mechanic).
	const bool bNearLeftCorner = Edge.bHasLeftCorner && (DistLeftCm <= SpaceCoverConstants::CornerDetectMarginCm);
	const bool bNearRightCorner = Edge.bHasRightCorner && (DistRightCm <= SpaceCoverConstants::CornerDetectMarginCm);

	if (bNearLeftCorner && !bNearRightCorner)
	{
		FacingShoulder = ESpaceCoverFacing::LeftShoulder;
		return;
	}
	if (bNearRightCorner && !bNearLeftCorner)
	{
		FacingShoulder = ESpaceCoverFacing::RightShoulder;
		return;
	}

	// Otherwise align shoulder toward whichever lateral side of the cover the threat is positioned on.
	if (bHasThreat)
	{
		const FVector RightDir = Edge.GetRightDir();
		const double ThreatRightDot = FVector::DotProduct(ThreatLocationCm - Slot.StandLocationCm, RightDir);
		if (ThreatRightDot < -25.0 && (Slot.bCanPeekLeftCorner || Edge.bHasLeftCorner))
		{
			FacingShoulder = ESpaceCoverFacing::LeftShoulder;
		}
		else if (ThreatRightDot > 25.0 && (Slot.bCanPeekRightCorner || Edge.bHasRightCorner))
		{
			FacingShoulder = ESpaceCoverFacing::RightShoulder;
		}
	}
}

ESpaceCoverState FSpaceDivisionCoverController::ChoosePeekState(
	const FSpaceCoverEdge& Edge,
	const FSpaceCoverSlot& Slot,
	const FVector& ThreatLocationCm) const
{
	const float EdgeLenCm = Edge.GetLengthCm();
	const float DistLeftCm = CurrentEdgeAlpha01 * EdgeLenCm;
	const float DistRightCm = (1.0f - CurrentEdgeAlpha01) * EdgeLenCm;
	const bool bCanLeft = Slot.bCanPeekLeftCorner || (Edge.bHasLeftCorner && DistLeftCm <= SpaceCoverConstants::CornerDetectMarginCm);
	const bool bCanRight = Slot.bCanPeekRightCorner || (Edge.bHasRightCorner && DistRightCm <= SpaceCoverConstants::CornerDetectMarginCm);

	// High cover (>= 1.55 m): NEVER peek over top; always lean cleanly around Left or Right corner!
	if (Slot.CoverHeight == ESpaceCoverHeight::High)
	{
		if (bCanLeft && !bCanRight)
		{
			return ESpaceCoverState::CoverPeekLeftCorner;
		}
		if (bCanRight && !bCanLeft)
		{
			return ESpaceCoverState::CoverPeekRightCorner;
		}
		if (bCanLeft && bCanRight)
		{
			// Pick whichever corner is closer to our current position (or matches threat lateral bias).
			if (FMath::Abs(DistLeftCm - DistRightCm) > 10.0f)
			{
				return (DistLeftCm < DistRightCm)
					? ESpaceCoverState::CoverPeekLeftCorner
					: ESpaceCoverState::CoverPeekRightCorner;
			}
			const FVector RightDir = Edge.GetRightDir();
			const double ThreatSide = FVector::DotProduct(ThreatLocationCm - Slot.StandLocationCm, RightDir);
			return (ThreatSide < 0.0)
				? ESpaceCoverState::CoverPeekLeftCorner
				: ESpaceCoverState::CoverPeekRightCorner;
		}
		return ESpaceCoverState::CoverIdle;
	}

	// Low cover (0.85..1.35 m): prefers CoverPeekOverTop, or corner lean when directly at an open corner.
	if (Slot.CoverHeight == ESpaceCoverHeight::Low)
	{
		const FVector RightDir = Edge.GetRightDir();
		const FVector ToThreat = FSpaceCoverQuery::ProjectOntoTangentPlane(ThreatLocationCm - Slot.StandLocationCm, Edge.UpVector);
		const double ThreatSideCos = !ToThreat.IsNearlyZero()
			? FVector::DotProduct(ToThreat.GetSafeNormal(), RightDir)
			: 0.0;

		if (bCanLeft && DistLeftCm <= SpaceCoverConstants::CornerDetectMarginCm * 0.75f && ThreatSideCos < -0.35)
		{
			return ESpaceCoverState::CoverPeekLeftCorner;
		}
		if (bCanRight && DistRightCm <= SpaceCoverConstants::CornerDetectMarginCm * 0.75f && ThreatSideCos > 0.35)
		{
			return ESpaceCoverState::CoverPeekRightCorner;
		}
		if (Slot.bCanPeekOverTop)
		{
			return ESpaceCoverState::CoverPeekOverTop;
		}
		if (bCanLeft)
		{
			return ESpaceCoverState::CoverPeekLeftCorner;
		}
		if (bCanRight)
		{
			return ESpaceCoverState::CoverPeekRightCorner;
		}
	}

	return ESpaceCoverState::CoverIdle;
}

bool FSpaceDivisionCoverController::TryStartCoverToCoverDash(
	const FSpaceDivisionCoverInput& Input,
	FSpaceCoverQuery& Query)
{
	if (!Input.bAllowCoverToCoverDash || Input.OccupantId == INDEX_NONE)
	{
		return false;
	}

	FSpaceCoverQueryParams DashParams;
	DashParams.SearchOriginCm = Input.ActorLocationCm;
	DashParams.ThreatLocationCm = Input.ThreatLocationCm;
	DashParams.ThreatForwardDir = Input.ThreatForwardDir;
	DashParams.UpVector = Input.UpVector;
	DashParams.MaxSearchRadiusCm = Input.MaxSearchRadiusCm;
	DashParams.MaxDashDistanceCm = Input.MaxDashDistanceCm;
	DashParams.RequesterId = Input.OccupantId;
	DashParams.WeaponStance = Input.WeaponStance;
	DashParams.bPreferHighCover = Input.bPreferHighCover;
	DashParams.bPreferFlanking = Input.bPreferFlanking;
	DashParams.SquadmatePositionsCm = Input.SquadmatePositionsCm;
	DashParams.DashPathClearPredicate = Input.DashPathClearPredicate;

	FSpaceCoverQueryResult DashTarget;
	if (!Query.FindAdjacentCoverForDash(ActiveSlotId, DashParams, DashTarget))
	{
		return false;
	}

	return CommandDashToSlot(DashTarget.Slot.SlotId, Input.OccupantId, Input.ActorLocationCm, Query);
}

FSpaceCoverAnimSnapshot FSpaceDivisionCoverController::Tick(
	float DeltaSeconds,
	const FSpaceDivisionCoverInput& Input,
	FSpaceCoverQuery& Query)
{
	const float SafeDt = FMath::Clamp(DeltaSeconds, 0.0f, 0.25f);
	StateTimerSec += SafeDt;

	const FSpaceCoverSlot* ActiveSlot = (ActiveSlotId != INDEX_NONE) ? Query.FindSlot(ActiveSlotId) : nullptr;
	const FSpaceCoverEdge* ActiveEdge = (ActiveEdgeId != INDEX_NONE) ? Query.FindEdge(ActiveEdgeId) : nullptr;

	// If our held slot vanished (e.g., building streamed out), reset cleanly to Exposed.
	if (State != ESpaceCoverState::Exposed && State != ESpaceCoverState::VaultingOverLowCover)
	{
		if (ActiveSlot == nullptr || ActiveEdge == nullptr)
		{
			Reset(nullptr, Input.OccupantId);
			return BuildSnapshot(SafeDt, Input, Query);
		}
		ActiveCoverHeight = ActiveSlot->CoverHeight;
	}

	// Track time spent settled behind cover for suppression/relocation pacing.
	if (State == ESpaceCoverState::CoverIdle ||
		State == ESpaceCoverState::CoverMoveAlongEdge ||
		State == ESpaceCoverState::CoverPeekOverTop ||
		State == ESpaceCoverState::CoverPeekLeftCorner ||
		State == ESpaceCoverState::CoverPeekRightCorner ||
		State == ESpaceCoverState::CoverBlindFire ||
		State == ESpaceCoverState::CoverReloading)
	{
		TimeInCurrentCoverSec += SafeDt;
	}

	// Evaluate flanked status whenever we have a valid threat and active cover.
	float ConcealmentDot = 1.0f;
	const bool bIsFlankedNow = (Input.bHasThreat && ActiveSlot != nullptr)
		? FSpaceCoverQuery::IsFlankedByThreat(
			ActiveSlot->StandLocationCm,
			ActiveSlot->WallNormal,
			Input.ThreatLocationCm,
			Input.UpVector,
			ConcealmentDot)
		: false;

	const bool bReloadRequested = Input.bWantsReload || Input.bIsReloading;
	const bool bHeavySuppressionRelocate = Input.bHasThreat && Input.bUnderSuppression &&
		(Input.SuppressionLevel01 >= 0.85f) && (TimeInCurrentCoverSec >= 0.6f);

	switch (State)
	{
	case ESpaceCoverState::Exposed:
	{
		if (Input.bHasThreat && Input.bAutoSeekCover && Input.OccupantId != INDEX_NONE)
		{
			FSpaceCoverQueryParams QueryParams;
			QueryParams.SearchOriginCm = Input.ActorLocationCm;
			QueryParams.ThreatLocationCm = Input.ThreatLocationCm;
			QueryParams.ThreatForwardDir = Input.ThreatForwardDir;
			QueryParams.UpVector = Input.UpVector;
			QueryParams.MaxSearchRadiusCm = Input.MaxSearchRadiusCm;
			QueryParams.MaxDashDistanceCm = Input.MaxDashDistanceCm;
			QueryParams.RequesterId = Input.OccupantId;
			QueryParams.WeaponStance = Input.WeaponStance;
			QueryParams.bPreferHighCover = Input.bPreferHighCover;
			QueryParams.bPreferFlanking = Input.bPreferFlanking;
			QueryParams.SquadmatePositionsCm = Input.SquadmatePositionsCm;
			QueryParams.DashPathClearPredicate = Input.DashPathClearPredicate;

			FSpaceCoverQueryResult Found;
			int32 Handle = INDEX_NONE;
			if (Query.ClaimBestCover(QueryParams, Found, Handle))
			{
				AssignClaimedSlot(Found.Slot.SlotId, Handle, Query, false);
				ActiveSlot = Query.FindSlot(ActiveSlotId);
				ActiveEdge = Query.FindEdge(ActiveEdgeId);
			}
		}
		break;
	}

	case ESpaceCoverState::ApproachingCover:
	{
		if (ActiveSlot != nullptr && ActiveEdge != nullptr)
		{
			const float DistToStandCm = static_cast<float>(
				FSpaceCoverQuery::ProjectOntoTangentPlane(
					ActiveSlot->StandLocationCm - Input.ActorLocationCm,
					Input.UpVector).Size());
			if (DistToStandCm <= SpaceCoverConstants::CoverArrivalToleranceCm)
			{
				CurrentEdgeAlpha01 = ActiveSlot->EdgeAlpha01;
				CurrentAnchorLocationCm = ActiveSlot->StandLocationCm;
				UpdateShoulderFacingForEdge(*ActiveEdge, *ActiveSlot, Input.ThreatLocationCm, Input.bHasThreat);
				TransitionTo(ESpaceCoverState::CoverIdle);
			}
		}
		break;
	}

	case ESpaceCoverState::CoverIdle:
	{
		if (ActiveSlot != nullptr && ActiveEdge != nullptr)
		{
			UpdateShoulderFacingForEdge(*ActiveEdge, *ActiveSlot, Input.ThreatLocationCm, Input.bHasThreat);

			// 1. Flank or extreme suppression -> Division CoverToCoverDash!
			if (bIsFlankedNow || bHeavySuppressionRelocate)
			{
				if (TryStartCoverToCoverDash(Input, Query))
				{
					break;
				}
				if (bIsFlankedNow)
				{
					// Cover is compromised with no fallback cover in range -> disengage to Exposed.
					Reset(&Query, Input.OccupantId);
					break;
				}
			}

			// 2. Reloading -> stay tucked safely in CoverReloading.
			if (bReloadRequested)
			{
				TransitionTo(ESpaceCoverState::CoverReloading);
				break;
			}

			// 3. Vault over low cover if requested.
			if (Input.bWantsVault && ActiveSlot->bCanVaultOver && ActiveSlot->CoverHeight == ESpaceCoverHeight::Low)
			{
				VaultStartLocationCm = CurrentAnchorLocationCm;
				VaultWallNormal = ActiveSlot->WallNormal;
				VaultEndLocationCm = ActiveSlot->SurfaceLocationCm +
					VaultWallNormal * static_cast<double>(SpaceCoverConstants::CoverBackOffsetCm + VaultForwardOvershootCm);
				Query.ReleaseSlot(ActiveSlotId, Input.OccupantId);
				ActiveSlotId = INDEX_NONE;
				ActiveEdgeId = INDEX_NONE;
				ActiveClaimHandle = INDEX_NONE;
				TransitionTo(ESpaceCoverState::VaultingOverLowCover);
				break;
			}

			// 4. Lateral shimmy along cover edge.
			if (FMath::Abs(Input.DesiredEdgeSlideAxis) > 0.15f)
			{
				TransitionTo(ESpaceCoverState::CoverMoveAlongEdge);
				break;
			}

			// 5. Peek or Blind-Fire when cooldown elapsed and combatant wants to fire.
			if (Input.bHasThreat && Input.bWantsToFire && StateTimerSec >= Input.CoverCooldownSec)
			{
				if (Input.bUnderSuppression && Input.SuppressionLevel01 >= 0.55f)
				{
					TransitionTo(ESpaceCoverState::CoverBlindFire);
				}
				else
				{
					const ESpaceCoverState ChosenPeek = ChoosePeekState(*ActiveEdge, *ActiveSlot, Input.ThreatLocationCm);
					if (ChosenPeek == ESpaceCoverState::CoverPeekLeftCorner)
					{
						FacingShoulder = ESpaceCoverFacing::LeftShoulder;
					}
					else if (ChosenPeek == ESpaceCoverState::CoverPeekRightCorner)
					{
						FacingShoulder = ESpaceCoverFacing::RightShoulder;
					}
					if (ChosenPeek != ESpaceCoverState::CoverIdle)
					{
						TransitionTo(ChosenPeek);
					}
				}
			}
		}
		break;
	}

	case ESpaceCoverState::CoverMoveAlongEdge:
	{
		if (ActiveSlot != nullptr && ActiveEdge != nullptr)
		{
			if (bIsFlankedNow && TryStartCoverToCoverDash(Input, Query))
			{
				break;
			}
			if (bReloadRequested)
			{
				TransitionTo(ESpaceCoverState::CoverReloading);
				break;
			}
			if (FMath::Abs(Input.DesiredEdgeSlideAxis) <= 0.15f)
			{
				TransitionTo(ESpaceCoverState::CoverIdle);
				break;
			}

			const float MoveSpeedCm = (ActiveCoverHeight == ESpaceCoverHeight::Low)
				? SpaceCoverConstants::CoverMoveLowSpeedCm
				: SpaceCoverConstants::CoverMoveHighSpeedCm;
			const float EdgeLenCm = FMath::Max(1.0f, ActiveEdge->GetLengthCm());
			const float DeltaAlpha = (Input.DesiredEdgeSlideAxis * MoveSpeedCm * SafeDt) / EdgeLenCm;
			CurrentEdgeAlpha01 = FMath::Clamp(CurrentEdgeAlpha01 + DeltaAlpha, 0.0f, 1.0f);
			CurrentAnchorLocationCm = ActiveEdge->GetStandPointAtAlpha(CurrentEdgeAlpha01, SpaceCoverConstants::CoverBackOffsetCm);

			// Clean shoulder flip matching slide direction and corner proximity.
			FacingShoulder = (Input.DesiredEdgeSlideAxis < 0.0f)
				? ESpaceCoverFacing::LeftShoulder
				: ESpaceCoverFacing::RightShoulder;
			UpdateShoulderFacingForEdge(*ActiveEdge, *ActiveSlot, Input.ThreatLocationCm, Input.bHasThreat);
		}
		break;
	}

	case ESpaceCoverState::CoverPeekOverTop:
	case ESpaceCoverState::CoverPeekLeftCorner:
	case ESpaceCoverState::CoverPeekRightCorner:
	case ESpaceCoverState::CoverBlindFire:
	{
		// Automatic duck-back behind cover immediately upon reload!
		if (bReloadRequested)
		{
			TransitionTo(ESpaceCoverState::CoverReloading);
			break;
		}
		// Immediate reaction to being flanked while peeking.
		if (bIsFlankedNow)
		{
			if (!TryStartCoverToCoverDash(Input, Query))
			{
				TransitionTo(ESpaceCoverState::CoverIdle);
			}
			break;
		}
		// Duck back if burst completed, no longer firing, or suppressed during exposed peek.
		const bool bSuppressedOutOfExposedPeek =
			(State != ESpaceCoverState::CoverBlindFire) &&
			Input.bUnderSuppression &&
			(Input.SuppressionLevel01 >= 0.65f);
		if (!Input.bHasThreat || !Input.bWantsToFire || StateTimerSec >= Input.BurstDurationSec || bSuppressedOutOfExposedPeek)
		{
			TransitionTo(ESpaceCoverState::CoverIdle);
		}
		break;
	}

	case ESpaceCoverState::CoverReloading:
	{
		// If flanked mid-reload, survive by dashing to new cover immediately.
		if (bIsFlankedNow && TryStartCoverToCoverDash(Input, Query))
		{
			break;
		}
		// Stay ducked behind cover until reload completes.
		if (!Input.bIsReloading && StateTimerSec >= Input.ReloadDurationSec)
		{
			TransitionTo(ESpaceCoverState::CoverIdle);
		}
		break;
	}

	case ESpaceCoverState::CoverToCoverDash:
	{
		if (ActiveSlot != nullptr && ActiveEdge != nullptr)
		{
			DashTargetLocationCm = ActiveSlot->StandLocationCm;
			const float TotalDistCm = static_cast<float>(FVector::Dist(DashStartLocationCm, DashTargetLocationCm));
			const float StepAlpha = (TotalDistCm > 1.0f)
				? ((SpaceCoverConstants::CoverToCoverDashSpeedCm * SafeDt) / TotalDistCm)
				: 1.0f;
			DashProgress01 = FMath::Clamp(DashProgress01 + StepAlpha, 0.0f, 1.0f);
			CurrentAnchorLocationCm = FMath::Lerp(DashStartLocationCm, DashTargetLocationCm, static_cast<double>(DashProgress01));

			const float ActorDistToTargetCm = static_cast<float>(
				FSpaceCoverQuery::ProjectOntoTangentPlane(
					DashTargetLocationCm - Input.ActorLocationCm,
					Input.UpVector).Size());
			if (DashProgress01 >= 1.0f || ActorDistToTargetCm <= SpaceCoverConstants::CoverArrivalToleranceCm)
			{
				CurrentEdgeAlpha01 = ActiveSlot->EdgeAlpha01;
				CurrentAnchorLocationCm = ActiveSlot->StandLocationCm;
				UpdateShoulderFacingForEdge(*ActiveEdge, *ActiveSlot, Input.ThreatLocationCm, Input.bHasThreat);
				TransitionTo(ESpaceCoverState::CoverIdle);
			}
		}
		break;
	}

	case ESpaceCoverState::VaultingOverLowCover:
	{
		const float VaultAlpha = FMath::Clamp(StateTimerSec / VaultDurationSec, 0.0f, 1.0f);
		CurrentAnchorLocationCm = FMath::Lerp(VaultStartLocationCm, VaultEndLocationCm, static_cast<double>(VaultAlpha));
		if (VaultAlpha >= 1.0f)
		{
			ActiveCoverHeight = ESpaceCoverHeight::None;
			TransitionTo(ESpaceCoverState::Exposed);
		}
		break;
	}

	default:
		TransitionTo(ESpaceCoverState::Exposed);
		break;
	}

	return BuildSnapshot(SafeDt, Input, Query);
}

FSpaceCoverAnimSnapshot FSpaceDivisionCoverController::BuildSnapshot(
	float DeltaSeconds,
	const FSpaceDivisionCoverInput& Input,
	const FSpaceCoverQuery& Query)
{
	const FSpaceCoverSlot* Slot = (ActiveSlotId != INDEX_NONE) ? Query.FindSlot(ActiveSlotId) : nullptr;
	const FSpaceCoverEdge* Edge = (ActiveEdgeId != INDEX_NONE) ? Query.FindEdge(ActiveEdgeId) : nullptr;

	float TargetPeekAlpha = 0.0f;
	float TargetCrouchAlpha = 0.0f;
	float TargetBlindFireAlpha = 0.0f;
	float DashSpeed = 0.0f;
	uint8 BridgePeekMode = 0u;
	bool bFlush = false;
	bool bVault = false;

	const bool bIsLow = (ActiveCoverHeight == ESpaceCoverHeight::Low);

	switch (State)
	{
	case ESpaceCoverState::Exposed:
		TargetPeekAlpha = 0.0f;
		TargetCrouchAlpha = 0.0f;
		break;

	case ESpaceCoverState::ApproachingCover:
		TargetCrouchAlpha = bIsLow ? 0.35f : 0.0f;
		DashSpeed = SpaceCoverConstants::CoverApproachSpeedCm;
		break;

	case ESpaceCoverState::CoverIdle:
		TargetCrouchAlpha = bIsLow ? 1.0f : 0.0f;
		bFlush = true;
		break;

	case ESpaceCoverState::CoverMoveAlongEdge:
		TargetCrouchAlpha = bIsLow ? 1.0f : 0.0f;
		DashSpeed = bIsLow ? SpaceCoverConstants::CoverMoveLowSpeedCm : SpaceCoverConstants::CoverMoveHighSpeedCm;
		bFlush = true;
		break;

	case ESpaceCoverState::CoverPeekOverTop:
		TargetPeekAlpha = 1.0f;
		TargetCrouchAlpha = 0.25f; // Rises from low crouch to clear top lip
		BridgePeekMode = 1u;       // PopUp
		break;

	case ESpaceCoverState::CoverPeekLeftCorner:
		TargetPeekAlpha = 1.0f;
		TargetCrouchAlpha = bIsLow ? 0.85f : 0.0f;
		BridgePeekMode = 2u;       // LeanLeft
		break;

	case ESpaceCoverState::CoverPeekRightCorner:
		TargetPeekAlpha = 1.0f;
		TargetCrouchAlpha = bIsLow ? 0.85f : 0.0f;
		BridgePeekMode = 3u;       // LeanRight
		break;

	case ESpaceCoverState::CoverBlindFire:
		TargetBlindFireAlpha = 1.0f;
		TargetCrouchAlpha = bIsLow ? 1.0f : 0.0f;
		BridgePeekMode = bIsLow ? 1u : ((FacingShoulder == ESpaceCoverFacing::LeftShoulder) ? 2u : 3u);
		bFlush = true;
		break;

	case ESpaceCoverState::CoverReloading:
		TargetPeekAlpha = 0.0f;
		TargetBlindFireAlpha = 0.0f;
		TargetCrouchAlpha = bIsLow ? 1.0f : 0.0f;
		bFlush = true;
		break;

	case ESpaceCoverState::CoverToCoverDash:
		TargetPeekAlpha = 0.0f;
		TargetCrouchAlpha = 0.35f; // Signature Division low-profile tactical sprint
		DashSpeed = SpaceCoverConstants::CoverToCoverDashSpeedCm;
		break;

	case ESpaceCoverState::VaultingOverLowCover:
		TargetPeekAlpha = 0.0f;
		TargetCrouchAlpha = 0.0f;
		DashSpeed = SpaceCoverConstants::VaultOverSpeedCm;
		bVault = true;
		break;

	default:
		break;
	}

	const float BlendDt = FMath::Max(DeltaSeconds, 1.0f / 60.0f);
	SmoothedPeekAlpha = MoveTowardsFloat(SmoothedPeekAlpha, TargetPeekAlpha, CoverPeekBlendRate * BlendDt);
	SmoothedCrouchAlpha = MoveTowardsFloat(SmoothedCrouchAlpha, TargetCrouchAlpha, CoverCrouchBlendRate * BlendDt);
	SmoothedBlindFireAlpha = MoveTowardsFloat(SmoothedBlindFireAlpha, TargetBlindFireAlpha, CoverBlindFireBlendRate * BlendDt);

	FSpaceCoverAnimSnapshot Snap;
	Snap.CoverState = State;
	Snap.CoverHeight = ActiveCoverHeight;
	Snap.FacingShoulder = FacingShoulder;
	Snap.WallNormalWorld = (Slot != nullptr)
		? Slot->WallNormal
		: (bVault ? VaultWallNormal : FVector::ZeroVector);
	Snap.DesiredActorLocationCm = (State == ESpaceCoverState::Exposed)
		? Input.ActorLocationCm
		: ((Slot != nullptr && State == ESpaceCoverState::ApproachingCover) ? Slot->StandLocationCm : CurrentAnchorLocationCm);

	if (Slot != nullptr && Edge != nullptr)
	{
		if (State == ESpaceCoverState::CoverPeekLeftCorner)
		{
			Snap.PeekTargetWorldCm = Slot->LeftPeekWorldCm;
		}
		else if (State == ESpaceCoverState::CoverPeekRightCorner)
		{
			Snap.PeekTargetWorldCm = Slot->RightPeekWorldCm;
		}
		else if (State == ESpaceCoverState::CoverPeekOverTop || (State == ESpaceCoverState::CoverBlindFire && bIsLow))
		{
			Snap.PeekTargetWorldCm = Slot->PopUpPeekWorldCm;
		}
		else if (State == ESpaceCoverState::CoverBlindFire)
		{
			Snap.PeekTargetWorldCm = (FacingShoulder == ESpaceCoverFacing::LeftShoulder)
				? Slot->LeftPeekWorldCm
				: Slot->RightPeekWorldCm;
		}
		else
		{
			Snap.PeekTargetWorldCm = Slot->StandLocationCm +
				Edge->UpVector * static_cast<double>(bIsLow ? 105.0f : SpaceCoverConstants::StandingEyeHeightCm);
		}
	}
	else
	{
		Snap.PeekTargetWorldCm = Input.ActorLocationCm +
			SafeUp(Input.UpVector) * static_cast<double>(SpaceCoverConstants::StandingEyeHeightCm);
	}

	Snap.PeekAlpha = FMath::Clamp(SmoothedPeekAlpha, 0.0f, 1.0f);
	Snap.CrouchAlpha = FMath::Clamp(SmoothedCrouchAlpha, 0.0f, 1.0f);
	Snap.BlindFireAlpha = FMath::Clamp(SmoothedBlindFireAlpha, 0.0f, 1.0f);
	Snap.DashSpeedCmPerSec = DashSpeed;
	Snap.BackOffsetCm = SpaceCoverConstants::CoverBackOffsetCm;
	Snap.CapsuleHalfHeightCm = FMath::Lerp(
		SpaceCoverConstants::StandingCapsuleHalfHeightCm,
		SpaceCoverConstants::LowCoverCapsuleHalfHeightCm,
		Snap.CrouchAlpha);
	Snap.PelvisDropCm = SpaceCoverConstants::LowCoverPelvisDropCm * Snap.CrouchAlpha;
	Snap.LegacyBridgePeekMode = BridgePeekMode;
	Snap.bBackFlushToWall = bFlush;
	Snap.bCanFireWeapon = (State == ESpaceCoverState::CoverPeekOverTop ||
		State == ESpaceCoverState::CoverPeekLeftCorner ||
		State == ESpaceCoverState::CoverPeekRightCorner)
			? (Snap.PeekAlpha >= 0.65f)
			: ((State == ESpaceCoverState::CoverBlindFire) && (Snap.BlindFireAlpha >= 0.65f));
	Snap.bVaulting = bVault;

	LastSnapshot = Snap;
	return Snap;
}

// ============================================================================
// USpaceCoverSubsystem — UWorldSubsystem & Dynamic World Cover Probing
// ============================================================================

void USpaceCoverSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	CoverQuery.Reset();
}

void USpaceCoverSubsystem::Deinitialize()
{
	CoverQuery.Reset();
	Super::Deinitialize();
}

int32 USpaceCoverSubsystem::ProbeWorldCoverAround(
	const FVector& OriginWorldCm,
	float ProbeRadiusCm,
	int32 RadialRayCount,
	const FVector& UpVector,
	const AActor* IgnoreActor)
{
	UWorld* World = GetWorld();
	if (World == nullptr || ProbeRadiusCm < SpaceCoverConstants::CoverBackOffsetCm || RadialRayCount <= 0)
	{
		return 0;
	}

	const FVector Up = SafeUp(UpVector);
	const FVector RefAxis = (FMath::Abs(FVector::DotProduct(Up, FVector::ForwardVector)) < 0.95)
		? FVector::ForwardVector
		: FVector::RightVector;
	const FVector BasisX = SafeTangentNormal(RefAxis, Up, FVector::ForwardVector);
	const FVector BasisY = FVector::CrossProduct(Up, BasisX).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);

	FCollisionQueryParams TraceParams(SCENE_QUERY_STAT(SpaceCoverWorldProbe), false, IgnoreActor);
	TraceParams.bReturnPhysicalMaterial = false;

	const int32 ClampedRays = FMath::Clamp(RadialRayCount, 4, 64);
	int32 RegisteredEdges = 0;

	for (int32 RayIdx = 0; RayIdx < ClampedRays; ++RayIdx)
	{
		const double AngleRad = (2.0 * UE_PI * static_cast<double>(RayIdx)) / static_cast<double>(ClampedRays);
		const FVector RayDir = (BasisX * FMath::Cos(AngleRad) + BasisY * FMath::Sin(AngleRad)).GetSafeNormal();

		// 1. Waist-height ray (85 cm) discovers candidate vertical cover surfaces.
		const FVector WaistStart = OriginWorldCm + Up * static_cast<double>(SpaceCoverConstants::ProbeWaistHeightCm);
		const FVector WaistEnd = WaistStart + RayDir * static_cast<double>(ProbeRadiusCm);

		FHitResult WaistHit;
		if (!World->LineTraceSingleByChannel(WaistHit, WaistStart, WaistEnd, ECC_WorldStatic, TraceParams))
		{
			continue;
		}
		if (!WaistHit.bBlockingHit)
		{
			continue;
		}

		// Reject floors, ramps, and ceilings.
		if (FMath::Abs(FVector::DotProduct(WaistHit.ImpactNormal, Up)) > static_cast<double>(SpaceCoverConstants::MaxVerticalWallNormalZ))
		{
			continue;
		}

		// WallNormal points FROM sheltered NPC side INTO the cover surface (opposite of ImpactNormal).
		const FVector WallNormal = SafeTangentNormal(-WaistHit.ImpactNormal, Up, RayDir);
		if (WallNormal.IsNearlyZero())
		{
			continue;
		}

		const FVector BaseSurfacePoint = WaistHit.ImpactPoint - Up * static_cast<double>(SpaceCoverConstants::ProbeWaistHeightCm);
		if (CoverQuery.HasNearbyEquivalentEdge(BaseSurfacePoint, WallNormal, 70.0f, 0.85f))
		{
			continue;
		}

		// 2. Head-height rays (140 cm low-top & 165 cm high-head) classify Low vs High cover.
		const FVector ProbeBackOrigin = BaseSurfacePoint - WallNormal * static_cast<double>(SpaceCoverConstants::CoverBackOffsetCm + 15.0f);
		const double ProbeDepth = static_cast<double>(SpaceCoverConstants::CoverBackOffsetCm + 55.0f);

		FHitResult LowTopHit;
		const bool bBlocksLowTop = World->LineTraceSingleByChannel(
			LowTopHit,
			ProbeBackOrigin + Up * static_cast<double>(SpaceCoverConstants::ProbeLowTopHeightCm),
			ProbeBackOrigin + Up * static_cast<double>(SpaceCoverConstants::ProbeLowTopHeightCm) + WallNormal * ProbeDepth,
			ECC_WorldStatic,
			TraceParams);

		FHitResult HighHeadHit;
		const bool bBlocksHighHead = World->LineTraceSingleByChannel(
			HighHeadHit,
			ProbeBackOrigin + Up * static_cast<double>(SpaceCoverConstants::ProbeHighHeadHeightCm),
			ProbeBackOrigin + Up * static_cast<double>(SpaceCoverConstants::ProbeHighHeadHeightCm) + WallNormal * ProbeDepth,
			ECC_WorldStatic,
			TraceParams);

		const float EstimatedHeightCm = bBlocksHighHead
			? 210.0f
			: (bBlocksLowTop ? 155.0f : 108.0f);

		// 3. Step left & right along wall tangent to measure continuous edge span and detect open corners.
		const FVector RightDir = ComputeEdgeRight(WallNormal, Up);
		const double StepCm = static_cast<double>(SpaceCoverConstants::ProbeCornerStepLateralCm);
		constexpr int32 MaxLateralSteps = 4;

		double LeftExtentCm = 0.0;
		bool bHasLeftCorner = false;
		for (int32 Step = 1; Step <= MaxLateralSteps; ++Step)
		{
			const FVector TestBase = BaseSurfacePoint - RightDir * (StepCm * static_cast<double>(Step));
			const FVector TestStart = TestBase - WallNormal * static_cast<double>(SpaceCoverConstants::CoverBackOffsetCm + 15.0f)
				+ Up * static_cast<double>(SpaceCoverConstants::ProbeWaistHeightCm);
			const FVector TestEnd = TestStart + WallNormal * ProbeDepth;
			FHitResult SideHit;
			if (World->LineTraceSingleByChannel(SideHit, TestStart, TestEnd, ECC_WorldStatic, TraceParams) &&
				SideHit.bBlockingHit &&
				FVector::DotProduct(-SideHit.ImpactNormal, WallNormal) > 0.75)
			{
				LeftExtentCm = StepCm * static_cast<double>(Step);
			}
			else
			{
				bHasLeftCorner = true;
				break;
			}
		}

		double RightExtentCm = 0.0;
		bool bHasRightCorner = false;
		for (int32 Step = 1; Step <= MaxLateralSteps; ++Step)
		{
			const FVector TestBase = BaseSurfacePoint + RightDir * (StepCm * static_cast<double>(Step));
			const FVector TestStart = TestBase - WallNormal * static_cast<double>(SpaceCoverConstants::CoverBackOffsetCm + 15.0f)
				+ Up * static_cast<double>(SpaceCoverConstants::ProbeWaistHeightCm);
			const FVector TestEnd = TestStart + WallNormal * ProbeDepth;
			FHitResult SideHit;
			if (World->LineTraceSingleByChannel(SideHit, TestStart, TestEnd, ECC_WorldStatic, TraceParams) &&
				SideHit.bBlockingHit &&
				FVector::DotProduct(-SideHit.ImpactNormal, WallNormal) > 0.75)
			{
				RightExtentCm = StepCm * static_cast<double>(Step);
			}
			else
			{
				bHasRightCorner = true;
				break;
			}
		}

		const FVector EdgeStartCm = BaseSurfacePoint - RightDir * FMath::Max(LeftExtentCm, 30.0);
		const FVector EdgeEndCm = BaseSurfacePoint + RightDir * FMath::Max(RightExtentCm, 30.0);
		const bool bCanVault = (!bBlocksLowTop && !bBlocksHighHead);

		if (CoverQuery.RegisterCoverEdge(
				EdgeStartCm,
				EdgeEndCm,
				WallNormal,
				EstimatedHeightCm,
				bHasLeftCorner,
				bHasRightCorner,
				bCanVault,
				FName(TEXT("world_probe_cover")),
				NAME_None,
				INDEX_NONE,
				Up,
				true) != INDEX_NONE)
		{
			++RegisteredEdges;
		}
	}

	return RegisteredEdges;
}

bool USpaceCoverSubsystem::IsDashPathClearInWorld(
	const FVector& FromCm,
	const FVector& ToCm,
	const FVector& UpVector,
	const AActor* IgnoreActor) const
{
	UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return true;
	}

	const FVector Up = SafeUp(UpVector);
	const FVector TraceStart = FromCm + Up * static_cast<double>(SpaceCoverConstants::ProbeWaistHeightCm);
	const FVector TraceEnd = ToCm + Up * static_cast<double>(SpaceCoverConstants::ProbeWaistHeightCm);

	FCollisionQueryParams TraceParams(SCENE_QUERY_STAT(SpaceCoverDashPath), false, IgnoreActor);
	FHitResult Hit;
	return !World->LineTraceSingleByChannel(Hit, TraceStart, TraceEnd, ECC_WorldStatic, TraceParams);
}

FSpaceCoverQueryParams USpaceCoverSubsystem::MakeWorldQueryParams(
	const FVector& SearchOriginCm,
	const FVector& ThreatLocationCm,
	int32 RequesterId,
	ESpaceStance WeaponStance,
	const FVector& UpVector,
	const AActor* IgnoreActor) const
{
	FSpaceCoverQueryParams Params;
	Params.SearchOriginCm = SearchOriginCm;
	Params.ThreatLocationCm = ThreatLocationCm;
	Params.RequesterId = RequesterId;
	Params.WeaponStance = WeaponStance;
	Params.UpVector = UpVector;
	Params.DashPathClearPredicate = [this, UpVector, IgnoreActor](const FVector& FromCm, const FVector& ToCm) -> bool
	{
		return IsDashPathClearInWorld(FromCm, ToCm, UpVector, IgnoreActor);
	};
	return Params;
}
