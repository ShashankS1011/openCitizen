#include "SpaceBenchWorld.h"

#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBenchFeet.h"
#include "SpaceSmartObjectRegistry.h"

namespace SpaceBench
{
	bool Enabled()
	{
		static const bool bEnabled = !FParse::Param(FCommandLine::Get(),TEXT("LegacyBench"));
		return bEnabled;
	}

	FSample AnimatedPose(const FState& Motion)
	{
		static const bool Legacy=FParse::Param(FCommandLine::Get(),TEXT("LegacyBenchFeet"));
		auto P=Motion.Sample();
		if (P.Active && !Legacy) { P.Feet=Footsteps(Motion,P); }
		return P;
	}

	static FVector Outward(const FSpaceSmartObjectClaim& Slot,const FVector& Up)
	{
		return FVector::VectorPlaneProject(Slot.FacingWorld,Up).GetSafeNormal();
	}

	FVector FloorAt(const FSpaceSmartObjectClaim& Slot,const FVector& Up,const FMark& Mark)
	{
		const FVector Face = Outward(Slot,Up);
		const FVector Floor = FVector::PointPlaneProject(Slot.SeatHipWorldCm,Slot.EntryStandWorldCm,Up);
		return Floor+Face*Mark.Fwd+(Up^Face)*Mark.Side+Up*Mark.Up;
	}

	FVector Facing(const FSpaceSmartObjectClaim& Slot,const FVector& Up,const FMark& Mark)
	{
		return FQuat(Up,FMath::DegreesToRadians(Mark.Yaw)).RotateVector(Outward(Slot,Up));
	}

	bool Begin(FState& Motion,const FSpaceSmartObjectClaim& Slot,const AActor& Walker,
		const FVector& Up,double HalfHeight,double Scale,double ExitAboveEntry,bool SideTakes)
	{
		Motion = {};
		if (!Enabled() || !Slot.IsValid() || !Slot.bHasSeatHip || Slot.MovingSeatIndex!=INDEX_NONE
			|| Slot.SlotKindMask!=ESpaceSmartSlotKind::SitPlazaBench || !Walker.GetWorld()) { return false; }
		const double SeatHeight = (Slot.SeatHipWorldCm-Slot.EntryStandWorldCm).Dot(Up)/Scale;
		const FVector Face = Outward(Slot,Up);
		if (!(SeatHeight>34. && SeatHeight<58. && Face.SizeSquared()>.98)) { return false; }
		const FVector Floor = FloorAt(Slot,Up,{});
		const FVector Side = Up^Face;
		const FVector Actor = Walker.GetActorLocation()-Up*HalfHeight;
		const FVector Start = Actor-Floor;
		const FVector Eye = Walker.GetActorForwardVector();
		const FVector Exit = Slot.EntryStandWorldCm-Floor;
		const double Yaw = FMath::RadiansToDegrees(FMath::Atan2(Eye.Dot(Side),Eye.Dot(Face)));
		if (!Motion.Enter({Start.Dot(Face),Start.Dot(Side),Start.Dot(Up),Yaw},
			{Exit.Dot(Face),Exit.Dot(Side),ExitAboveEntry,0.},Scale,SideTakes)) { return false; }

		// Only use a turning approach if it fits between this pedestrian
		// and the reserved entry. Existing claims own the actual cushion.
		const FVector Centre = Up*(92.*Scale);
		const FCollisionQueryParams Query(TEXT("BenchApproach"),false,&Walker);
		if (Walker.GetWorld()->SweepTestByChannel(Actor+Centre,Slot.EntryStandWorldCm+Centre,
			FQuat::FindBetweenNormals(FVector::UpVector,Up),ECC_Pawn,
			FCollisionShape::MakeCapsule(float(27.*Scale),float(73.*Scale)),Query))
		{
			Motion = {};
			return false;
		}
		return true;
	}
}
