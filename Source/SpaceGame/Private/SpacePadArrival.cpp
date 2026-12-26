#include "SpacePadArrival.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

namespace SpacePadArrival
{
	FPatch Inspect(const ASpaceSite& Site, const ASpaceShip& Ship, const ASpaceCharacter& Walker, FVector Here)
	{
		FPatch Patch;
		Patch.Floor=Here;
		const auto* World=Site.GetWorld();
		const auto* Body=Walker.GetCapsuleComponent();
		if (!World || !Body || Site.Pads().IsEmpty()) { return Patch; }
		const auto& Pad=Site.Pads()[0];
		const FVector Across=Pad.Up.Cross(Pad.Nose).GetSafeNormal();
		const FVector Ramp=Ship.FromShipM(Ship.RampFootM());
		const FVector Base=Pad.CentreCm+FVector::VectorPlaneProject(Here-Pad.CentreCm,Pad.Up);
		const FQuat Axes=FRotationMatrix::MakeFromXZ(Pad.Nose,Pad.Up).ToQuat();
		FCollisionQueryParams Deck(TEXT("ArrivalDeck"),false,&Walker);
		Deck.AddIgnoredActor(&Ship);
		// Only the deck under this berth is eligible. The planet, sand,
		// apron roof and ship parts cannot substitute for a missing floor.
		const auto Support=[&](FVector P, FVector& Out)
		{
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit,P+Pad.Up*58.,P-Pad.Up*21.,ECC_Visibility,Deck)
				|| Hit.GetActor()!=&Site || Hit.ImpactNormal.Dot(Pad.Up)<.944 ||
				FMath::Abs((Hit.ImpactPoint-Pad.CentreCm).Dot(Pad.Up))>9.25) { return false; }
			Out=Hit.ImpactPoint;
			return true;
		};
		Patch.bSupport=Support(Base,Patch.Floor);
		const double Radius=Body->GetScaledCapsuleRadius();
		const double Height=Body->GetScaledCapsuleHalfHeight();
		const double Margin=FMath::Max(Radius+7.,47.);
		for (const FVector Edge : {Pad.Nose,-Pad.Nose,Across,-Across})
		{
			FVector At;
			Patch.bSupport &= Support(Base+Edge*Margin,At);
		}
		const FCollisionShape Capsule=FCollisionShape::MakeCapsule(Radius+2.,Height);
		FCollisionQueryParams Space(TEXT("ArrivalClearance"),true,&Walker);
		Patch.bRoom=!World->OverlapBlockingTestByChannel(Patch.Floor+Pad.Up*(Height+6.),Axes,ECC_Pawn,Capsule,Space);
		// The ship's own silhouette should be visible right across its
		// flank. The ramp and door need a second, lower sightline too.
		const FVector Eye=Patch.Floor+Pad.Up*161.;
		const auto Clear=[&](FVector Target)
		{
			return !World->LineTraceTestByChannel(Eye,Target,ECC_Visibility,Deck);
		};
		Patch.bRamp=Clear(Ramp+Pad.Up*29.) && Clear(Ship.FromShipM(Ship.Class().DoorM)+Pad.Up*71.);
		Patch.bHull=Clear(Pad.CentreCm+Pad.Up*189.) && Clear(Pad.CentreCm+Pad.Nose*616.+Pad.Up*196.);

		// Check the actual corridor to the lowered ramp. A small rise is
		// fine, a dropped edge, utility cabinet or head-height spar isn't.
		const FVector Toe=Pad.CentreCm+FVector::VectorPlaneProject(Ramp-Pad.CentreCm,Pad.Up);
		// Approach alongside the ramp before turning across its foot.
		// A diagonal sweep to its centre would cut through the raised
		// edge of the ramp and miss the actual way in.
		const FVector Lift=Pad.Up*(Height+14.);
		// From ahead of the ship the way leads round its wing tip first.
		const double Side=(Base-Pad.CentreCm).Dot(Across)>0. ? 1. : -1.;
		const bool bAhead=(Base-Pad.CentreCm).Dot(Pad.Nose)>0.;
		const FVector Beam=Pad.CentreCm+Across*(Side*1550.);
		const FVector Behind=bAhead ? Pad.CentreCm-Pad.Nose*1550.+Across*(Side*1225.) : Base;
		const FVector StartOfTurn=Toe+(Behind-Toe).GetSafeNormal()*435.;
		const FVector Corner=Toe+Across*((Behind-Toe).Dot(Across)>0. ? 190. : -190.);
		const auto Cross=[&](FVector From,FVector End)
		{
			FHitResult Hit;
			if (World->SweepSingleByChannel(Hit,From+Lift,End+Lift,Axes,ECC_Pawn,Capsule,Space)) { return false; }
			const int32 Count=FMath::Max(1,FMath::CeilToInt(FVector::Dist(From,End)/72.));
			for (int32 I=1; I<=Count; ++I)
			{
				FVector At;
				if (!Support(FMath::Lerp(From,End,static_cast<double>(I)/Count),At)) { return false; }
			}
			return true;
		};
		Patch.bWalk=(!bAhead || (Cross(Base,Beam) && Cross(Beam,Behind))) && Cross(Behind,StartOfTurn) && Cross(StartOfTurn,Corner) && Cross(Corner,Toe);
		return Patch;
	}

	FPatch Choose(const ASpaceSite& Site, const ASpaceShip& Ship, const ASpaceCharacter& Walker)
	{
		const auto& Pad=Site.Pads()[0];
		const FVector Across=Pad.Up.Cross(Pad.Nose).GetSafeNormal();
		const bool bBasin=Site.SiteName()==TEXT("mos_karran_v2");
		// Local metres (+Y starboard). Bay 94 has a 44 m approach volume
		// and a 25.92 m octagonal pad. Its exposed boarding strip on the
		// bazaar side is four centimetres below the metal deck. Validate
		// more than one point in case a person or crate is in the way.
		constexpr double Basin[][2]={
			{3.99,-14.66}, {4.94,-14.17}, {3.51,-14.06}, {5.04,-14.74}, {3.85,-14.22}
		};
		const double Extent=FMath::Min(15.5,Pad.SizeM*.38);
		// The first two stand ahead of the ship: its lit side with the city behind it. The others look past its stern, out to sea.
		const double Quay[][2]={
			{17.,-13.}, {17.,13.}, {-Extent,.79*Extent}, {-Extent,-.79*Extent}, {-Extent,.58*Extent}, {-Extent,-.58*Extent}
		};
		const int32 Count=bBasin ? UE_ARRAY_COUNT(Basin) : UE_ARRAY_COUNT(Quay);
		FPatch Best;
		int32 BestScore=-1;
		// -PriorArrivalView: behind the ship again. Only Port Meridian's quay has its city on that side.
		const bool bCity=Site.SiteName()==TEXT("meridian_next_v2") && !FParse::Param(FCommandLine::Get(),TEXT("PriorArrivalView"));
		for (int32 I=bBasin || bCity ? 0 : 2; I<Count; ++I)
		{
			const auto& Offset=bBasin ? Basin[I] : Quay[I];
			const FVector Point=Pad.CentreCm+Pad.Nose*(100.*Offset[0])+Across*(100.*Offset[1]);
			FPatch Test=Inspect(Site,Ship,Walker,Point);
			Test.Index=I;
			if (!Test.bSupport && bBasin) { Test.Floor=Point-Pad.Up*4.; }
			const double Target=bBasin ? 99. : Offset[0]>0. ? -150. : 650.;
			Test.Facing=(Pad.CentreCm+Pad.Nose*Target-Point).GetSafeNormal();
			if (Test.Clear()) { return Test; }
			// Some worlds have not finished registering all components
			// before the first tick. Keep the best surveyed opening.
			const int32 Score=(Test.bSupport ? 16 : 0)+(Test.bRoom ? 8 : 0)
				+(Test.bRamp ? 4 : 0)+(Test.bWalk ? 2 : 0)+(Test.bHull ? 1 : 0);
			if (Score>BestScore) { BestScore=Score; Best=Test; }
		}
		return Best;
	}
}
