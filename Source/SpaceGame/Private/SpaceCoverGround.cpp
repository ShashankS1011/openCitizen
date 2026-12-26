#include "SpaceCoverGround.h"
#include "SpaceFightCost.h"

#include "CollisionQueryParams.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	using namespace SpaceCoverGround;

	/** Everything asked of one face is asked from a line this far in front of it. */
	constexpr double Off = 34.;

	struct FFace
	{
		const FAsk& Ask;
		FCollisionQueryParams Query;
		FVector Base, Normal, Right; // Base on the floor at the foot of the face; Right as seen by someone facing it

		FFace(const FAsk& InAsk) : Ask(InAsk), Query(FName(TEXT("CoverFace")), true)
		{
			if (Ask.Ignore) { Query.AddIgnoredActors(*Ask.Ignore); }
		}
		bool Trace(FHitResult& Hit, const FVector& From, const FVector& To) const { return Ask.World->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Query); }
		bool Clear(const FVector& From, const FVector& To) const { FHitResult Hit; return !Trace(Hit, From, To); }
		/** Whether the face is there, this far along it and this high. */
		bool Solid(const double Along, const double High) const
		{
			FHitResult Hit;
			const FVector From = Base+Right*Along+Normal*Off+Ask.Up*High;
			return Trace(Hit, From, From-Normal*(Off+16.)) && !Hit.bStartPenetrating && Hit.Distance > Off-14.;
		}
	};

	/** Tents and lean-tos are held up by ropes pegged out all round them. The ropes are drawn and not met, and whoever stood against the cloth had one through the chest. */
	bool Roped(const FHitResult& Hit)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRopedCover"));
		const UStaticMeshComponent* Part = bPrior ? nullptr : Cast<UStaticMeshComponent>(Hit.GetComponent());
		if (!Part || !Part->GetStaticMesh()) { return false; }
		const FString Name = Part->GetStaticMesh()->GetName();
		if (!Name.Contains(TEXT("jv_"))) { return false; }
		for (const TCHAR* Kind : {TEXT("tent"), TEXT("tarp"), TEXT("shack"), TEXT("sorting_bench"), TEXT("still_rig"), TEXT("pennant")}) { if (Name.Contains(Kind)) { return true; } }
		return false;
	}

	/** Where something stops being so between two values, to within a centimetre. */
	template <typename FTest> double Edge(double Yes, double No, FTest&& Test)
	{
		while (FMath::Abs(No-Yes) > .8) { const double Mid = (Yes+No)*.5; (Test(Mid) ? Yes : No) = Mid; }
		return Yes;
	}

	void Measure(FFace& Face, FFloor Floor, TArray<FSpot>& Out)
	{
		const FAsk& Ask = Face.Ask;
		double Top = Sky, Good = 0.;
		for (const double High : {32., 58., 76., 92., 108., 124., 140., 156., 172., 190.})
		{
			if (Face.Solid(0., High)) { Good = High; continue; }
			Top = High > 58. ? Edge(Good, High, [&](double Z) { return Face.Solid(0., Z); }) : 0.;
			break;
		}
		if (Top < 74.) { return; }
		// A lip or a ledge stands out from the face: it is what they come up against, so it counts as the face.
		double Lip = 0.;
		for (const double High : {Top-4., Top-11., Top-22., 118., 146.})
		{
			FHitResult Hit;
			const FVector From = Face.Base+Face.Normal*Off+Ask.Up*High;
			if (High < Top && High > 50. && High < 170. && Face.Trace(Hit, From, From-Face.Normal*Off) && !Hit.bStartPenetrating) { Lip = FMath::Max(Lip, Off-Hit.Distance); }
		}
		if (Lip > 1.) { Face.Base += Face.Normal*FMath::Min(Lip, 16.); }
		const bool bLow = Top < LeastTall, bOver = Top <= MostOver;
		const double Shin = 40., Chest = bLow ? FMath::Min(Top-9., 84.) : 138.;
		double Ends[2] = {0., 0.};
		bool bEnds[2] = {false, false};
		for (int32 I = 0; I < 2; ++I)
		{
			const double Sign = I == 0 ? 1. : -1.;
			const auto Holds = [&](double T) { return Face.Solid(Sign*T, Chest) && Face.Solid(Sign*T, Shin); };
			double Last = 0.;
			for (double T = 24.; T <= 264.; T += 24.)
			{
				if (Holds(T)) { Last = T; continue; }
				Ends[I] = Edge(Last, T, Holds);
				bEnds[I] = true;
				break;
			}
			if (!bEnds[I]) { Ends[I] = 264.; }
		}
		const double Width = Ends[0]+Ends[1];
		if (Width < 52.) { return; } // (a post hides nobody)
		const FVector Toward = (Ask.ThreatFloorCm-Face.Base).GetSafeNormal();
		const auto Offer = [&](const double At, const double Sign, const bool bRound, const bool bShootsOver)
		{
			FSpot Spot;
			const double End = Sign > 0. ? Ends[0] : -Ends[1];
			Spot.WallCm = Face.Base+Face.Right*At;
			Spot.Normal = Face.Normal;
			Spot.Along = Face.Right*Sign;
			Spot.EdgeCm = Face.Base+Face.Right*End;
			Spot.TopCm = Top;
			Spot.Side = Sign;
			Spot.bLow = bLow;
			Spot.bOver = bShootsOver;
			Spot.bRound = bRound;
			Spot.StandCm = Spot.WallCm+Face.Normal*(bLow ? 50. : 31.);
			// To the right the gun is at the outer shoulder and little else shows; to the left the whole chest has to come with it.
			Spot.OutCm = bShootsOver && !bRound ? Spot.StandCm : Spot.EdgeCm+Face.Normal*(bLow ? 50. : 36.)-Spot.Along*(Sign > 0. ? 14. : -4.);
			// Shooting back across the wall, the arm under the barrel goes into the end of it: further out, by as much as they aim across.
			static const bool bPriorSlant = FParse::Param(FCommandLine::Get(), TEXT("PriorSlantOut"));
			if (!bPriorSlant && !bLow && bRound) { Spot.OutCm += Spot.Along*FMath::Min(17., 34.*FMath::Max(0., -(Toward | Spot.Along))); }
			FVector Ground;
			for (FVector* Each : {&Spot.StandCm, &Spot.OutCm})
			{
				if (!Floor(*Each, Ground) || FMath::Abs((Ground-*Each) | Ask.Up) > 26.) { return; }
				*Each = Ground;
			}
			// Level under both boots, and no step between waiting and shooting: on a kerb's edge one foot hung in the air and the other stood in it.
			static const bool bPriorLevel = FParse::Param(FCommandLine::Get(), TEXT("PriorLevelStand"));
			if (!bPriorLevel)
			{
				if (FMath::Abs((Spot.OutCm-Spot.StandCm) | Ask.Up) > 11.) { return; }
				for (const FVector* Each : {&Spot.StandCm, &Spot.OutCm})
				{
					for (const double Foot : {-19., 19.}) { if (!Floor(*Each+Face.Right*Foot, Ground) || FMath::Abs((Ground-*Each) | Ask.Up) > 9.) { return; } }
					if (!bRound) { break; }
				}
			}
			// Room for a body, a way for the shot, and a wall in the way of theirs.
			FHitResult Hit;
			const FVector Body = Spot.StandCm+Ask.Up*(bLow ? 62. : 98.);
			if (Ask.World->SweepSingleByChannel(Hit, Body, Body+Ask.Up*.5, FRotationMatrix::MakeFromZ(Ask.Up).ToQuat(), ECC_Visibility,
				FCollisionShape::MakeCapsule(20.f, bLow ? 40.f : 66.f), Face.Query)) { return; }
			const FVector Muzzle = bRound ? Spot.EdgeCm+Spot.Along*13.+Face.Normal*20.+Ask.Up*(bLow ? 88. : 140.)
				: Spot.WallCm+Face.Normal*24.+Ask.Up*(Top+12.);
			Spot.bSees = Face.Clear(Muzzle, Ask.ThreatChestCm);
			if (!Spot.bSees && !Ask.bHide && !Ask.Shown.ContainsByPredicate([&](const FVector& At) { return Face.Clear(Muzzle, At); })) { return; }
			if (!Shields(Spot, Ask)) { return; }
			Out.Add(Spot);
		};
		// Shot over, they may be anywhere along it, nearest where they were looking from; shot round, just inside the end.
		if (bOver)
		{
			const double In = FMath::Min(Width*.5, 34.);
			Offer(FMath::Clamp(0., -Ends[1]+In, Ends[0]-In), Ends[0] <= Ends[1] ? 1. : -1., false, true);
		}
		for (int32 I = 0; I < 2; ++I)
		{
			if (!bEnds[I]) { continue; }
			const double Sign = I == 0 ? 1. : -1., In = FMath::Min(Width*.5, bLow ? (Sign > 0. ? 36. : 50.) : 46.);
			Offer(Sign*(Ends[I]-In), Sign, true, bOver);
		}
	}
}

bool SpaceCoverGround::Shields(const FSpot& Spot, const FAsk& Ask)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Shields);
	const FVector Gap = FVector::VectorPlaneProject(Ask.ThreatFloorCm-Spot.StandCm, Ask.Up).GetSafeNormal();
	if ((Gap | -Spot.Normal) < .30) { return false; }
	const FFace Face(Ask);
	FHitResult Hit;
	const FVector Body = Spot.StandCm+Ask.Up*(Spot.bLow ? FMath::Min(62., Spot.TopCm-14.) : 132.);
	return Face.Trace(Hit, Body, Ask.ThreatChestCm) && Hit.Distance < 190.;
}

TArray<SpaceCoverGround::FSpot> SpaceCoverGround::Find(const FAsk& Ask, FFloor Floor, const int32 Most)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceCoverFind);
	TArray<FSpot> Out;
	if (!Ask.World) { return Out; }
	const FVector Up = Ask.Up;
	const FVector Toward = FVector::VectorPlaneProject(Ask.ThreatFloorCm-Ask.FloorCm, Up).GetSafeNormal();
	if (Toward.IsNearlyZero()) { return Out; }
	const FVector Across = Up^Toward;
	TArray<FVector> From = Ask.Seeds;
	From.Add(Ask.FloorCm);
	for (const double Far : {130., 290., 480., 700., 960., 1250., 1700., 2250.})
	{
		if (Far > Ask.RadiusCm) { break; }
		const int32 Count = Far < 200. ? 6 : 9;
		for (int32 I = 0; I < Count; ++I)
		{
			const double Angle = UE_TWO_PI*(I+Ask.Turn+Far*.0031)/Count;
			From.Add(Ask.FloorCm+(Toward*FMath::Cos(Angle)+Across*FMath::Sin(Angle))*Far);
		}
	}
	FFace Face(Ask);
	TArray<FVector> Done;
	// (In a street every stool, post and kerb counted as a place that had been looked at. After sixteen of them the search was over, and people ran out onto a
	// meadow to fight there, from right beside a counter as high as their chest.)
	static const bool bPriorThin = FParse::Param(FCommandLine::Get(), TEXT("PriorThinSearch"));
	int32 Useless = 0;
	const int32 First = From.Num();
	for (int32 I = 0; I < From.Num() || (!bPriorThin && I == First && Out.Num() < 3); ++I)
	{
		if (Out.Num() >= Most) { break; }
		if (I == First && From.Num() == First)
		{
			// Hardly anything: between the places looked from so far.
			for (const double Far : {200., 380., 590., 830., 1100.})
			{
				if (Far > Ask.RadiusCm) { break; }
				const int32 Count = Far < 300. ? 8 : 12;
				for (int32 K = 0; K < Count; ++K) { const double Angle = UE_TWO_PI*(K+.5+Ask.Turn+Far*.0031)/Count; From.Add(Ask.FloorCm+(Toward*FMath::Cos(Angle)+Across*FMath::Sin(Angle))*Far); }
			}
			if (From.Num() == First) { break; }
		}
		const FVector Point = From[I];
		FHitResult Hit;
		const FVector Eye = Point+Up*46.;
		const FVector Way = FVector::VectorPlaneProject(Ask.ThreatFloorCm-Point, Up).GetSafeNormal();
		if (!Face.Trace(Hit, Eye, Eye+Way*330.) || Hit.bStartPenetrating || FMath::Abs(Hit.ImpactNormal | Up) > .3 || Roped(Hit)) { continue; }
		Face.Normal = FVector::VectorPlaneProject(Hit.ImpactNormal, Up).GetSafeNormal();
		if ((Face.Normal | -Way) < .42) { continue; }
		Face.Right = Up^-Face.Normal;
		FVector Ground;
		if (!Floor(Hit.ImpactPoint+Face.Normal*40., Ground) || FMath::Abs((Ground-Ask.FloorCm) | Up) > 160.) { continue; }
		Face.Base = Hit.ImpactPoint-Up*((Hit.ImpactPoint-Ground) | Up);
		if (Done.ContainsByPredicate([&](const FVector& Each) { return FVector::DistSquared(Each, Face.Base) < 70.*70.; })) { continue; }
		Done.Add(Face.Base);
		if (Done.Num()-Useless > 16 || Done.Num() > 60) { break; }
		const int32 Had = Out.Num();
		Measure(Face, Floor, Out);
		Useless += !bPriorThin && Out.Num() == Had;
	}
	return Out;
}
