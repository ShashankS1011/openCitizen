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

	/** The way off a seat: straight ahead, or for a stool at a table round to the aisle (degrees, positive to the sitter's right). */
	static double WayOff(const FSpaceSmartObjectClaim& Slot,const FVector& Up)
	{
		const FVector Face=Outward(Slot,Up), Out=FVector::VectorPlaneProject(Slot.EntryStandWorldCm-Slot.SeatHipWorldCm,Up);
		const double Degrees=FMath::RadiansToDegrees(FMath::Atan2(Out.Dot(Up^Face),Out.Dot(Face)));
		return FMath::Abs(Degrees)>45. ? Degrees : 0.;
	}

	bool Settle(FState& Motion,const FSpaceSmartObjectClaim& Slot,const FVector& Up,double Scale)
	{
		Motion = {};
		if (!Enabled() || !Slot.IsValid() || !Slot.bHasSeatHip || Slot.MovingSeatIndex!=INDEX_NONE
			|| Slot.SlotKindMask!=ESpaceSmartSlotKind::SitPlazaBench) { return false; }
		const double SeatHeight = (Slot.SeatHipWorldCm-Slot.EntryStandWorldCm).Dot(Up)/Scale, Off=WayOff(Slot,Up);
		if (!(SeatHeight>34. && SeatHeight<58. && FMath::Abs(Off)<125.)) { return false; }
		const FVector Face=FQuat(Up,FMath::DegreesToRadians(Off)).RotateVector(Outward(Slot,Up)), Exit=Slot.EntryStandWorldCm-FloorAt(Slot,Up,{});
		return Motion.Settle({Exit.Dot(Face),Exit.Dot(Up^Face),0.,0.},Scale,Off);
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
		const double Off = WayOff(Slot,Up);
		const FVector Face = FQuat(Up,FMath::DegreesToRadians(Off)).RotateVector(Outward(Slot,Up));
		if (!(SeatHeight>34. && SeatHeight<58. && Face.SizeSquared()>.98 && FMath::Abs(Off)<125.)) { return false; }
		const FVector Floor = FloorAt(Slot,Up,{});
		const FVector Side = Up^Face;
		const FVector Actor = Walker.GetActorLocation()-Up*HalfHeight;
		const FVector Start = Actor-Floor;
		const FVector Eye = Walker.GetActorForwardVector();
		const FVector Exit = Slot.EntryStandWorldCm-Floor;
		const double Yaw = FMath::RadiansToDegrees(FMath::Atan2(Eye.Dot(Side),Eye.Dot(Face)));
		if (!Motion.Enter({Start.Dot(Face),Start.Dot(Side),Start.Dot(Up),Yaw},
			{Exit.Dot(Face),Exit.Dot(Side),ExitAboveEntry,0.},Scale,SideTakes)) { return false; }
		Motion.Turned = Off;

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
