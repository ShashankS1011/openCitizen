#include "SpaceCarryTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "SpaceCarryLife.h"
#include "SpaceCharacter.h"
#include "SpaceChaseShot.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyPose.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "SpaceQuarterPatrons.h"
#include "SpaceTownsfolk.h"

/** The day walk (-CarryDay): on foot along the town's walks to whoever is there, a stop a few steps off them, and on to the next. */
namespace SpaceCarryDay
{
	constexpr double EyeCm = 170., StandClear = 150., Pace = 135., StandFor = 8.;
	/** -DayCorner: straight to the first company and there for good, three metres off: the same people in two films. */
	bool AtCorner() { static const bool bCorner = FParse::Param(FCommandLine::Get(), TEXT("DayCorner")); return bCorner; }
}
using namespace SpaceCarryDay;

/** How far it is to a wall (or anything else that high) that way, up to that far. */
double FSpaceCarryTake::Open(const ASpaceSite& Site, const FVector& From, const FVector& Way, const double Far) const
{
	FHitResult Hit;
	FCollisionQueryParams Query(FName(TEXT("CarryDay")), true, Goer.Get());
	FCollisionResponseParams Built;
	Built.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	return Site.GetWorld()->LineTraceSingleByChannel(Hit, From, From+Way*Far, ECC_Visibility, Query, Built) ? Hit.Distance : Far;
}

void FSpaceCarryTake::InTheMiddle(ASpaceSite& Site)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorMiddle"));
	if (bPrior || Path.Num() < 2) { return; }
	const FVector Up = Site.GetActorUpVector(), Ahead = FVector::VectorPlaneProject(Site.GetActorForwardVector(), Up).GetSafeNormal();
	constexpr double Each = 150., Beside = 50., Free = 350.;
	// (Out from under a colonnade as well, which is a kerb and five metres away: the lens went along behind the columns.)
	static const bool bPriorKerb = FParse::Param(FCommandLine::Get(), TEXT("PriorKerb"));
	const int32 Side = bPriorKerb ? 8 : 14, Wide = 2*Side+1;
	const double Kerb = bPriorKerb ? 13. : 27.;
	TArray<FVector> On;
	for (int32 I = 1; I < Path.Num(); ++I)
	{
		const int32 Steps = FMath::Max(1, FMath::CeilToInt(FVector::Dist(Path[I-1], Path[I])/Each));
		for (int32 S = 0; S < Steps; ++S) { On.Add(FMath::Lerp(Path[I-1], Path[I], static_cast<double>(S)/Steps)); }
	}
	On.Add(Path.Last());
	if (On.Num() < 6 || On.Num() > 160) { return; }
	const int32 Num = On.Num();
	TArray<FVector> At; At.SetNum(Num*Wide);
	TArray<double> Cost; Cost.Init(1.e6, Num*Wide);
	for (int32 I = 0; I < Num; ++I)
	{
		const FVector Out = (Up^FVector::VectorPlaneProject(On[FMath::Min(I+1, Num-1)]-On[FMath::Max(I-1, 0)], Up)).GetSafeNormal();
		const bool bEnd = I == 0 || I == Num-1;
		for (int32 K = 0; K < Wide; ++K)
		{
			FVector& P = At[I*Wide+K];
			P = On[I]+Out*(Beside*(K-Side));
			if (bEnd) { if (K == Side) { Cost[I*Wide+K] = 0.; } continue; }
			// (The same pavement, not down a kerb or over an edge.)
			const double Down = Open(Site, P+Up*60., -Up, 120.);
			if (K != Side && (Out.IsNearlyZero() || FMath::Abs(Down-60.) > Kerb)) { continue; }
			double Room = Free;
			for (int32 Ray = 0; Ray < 12; ++Ray) { Room = FMath::Min(Room, Open(Site, P+Up*EyeCm, Ahead.RotateAngleAxis(30.*Ray, Up), Free)); }
			// (By how far one sees along it as well: with room at the shoulder on every side it still went from column to column, each filling half the picture. -PriorLane)
			static const bool bPriorLane = FParse::Param(FCommandLine::Get(), TEXT("PriorLane"));
			double View = 1600.;
			if (!bPriorLane && Room > 60. && !Out.IsNearlyZero())
			{
				const FVector On_ = Out^Up;
				double All = 0.;
				for (const double Turn : {-22., -9., 0., 9., 22.}) { All += Open(Site, P+Up*EyeCm, On_.RotateAngleAxis(Turn, Up), 1600.)+Open(Site, P+Up*EyeCm, (-On_).RotateAngleAxis(Turn, Up), 1600.); }
				View = .1*All;
			}
			Cost[I*Wide+K] = 3.5*(1.-View/1600.)+3.*(1.-Room/Free)+.03*FMath::Abs(K-Side)+(Room < 70. ? 20. : 0.)+(FMath::Abs(Down-60.) > 13. ? .1 : 0.);
		}
	}
	// The cheapest line through them that goes over by no more than half a metre from one to the next.
	TArray<double> Sum = Cost;
	TArray<int32> From; From.Init(Side, Num*Wide);
	for (int32 I = 1; I < Num; ++I)
	{
		for (int32 K = 0; K < Wide; ++K)
		{
			double Best = 1.e6;
			for (int32 Was = FMath::Max(0, K-1); Was <= FMath::Min(Wide-1, K+1); ++Was)
			{
				if (Sum[(I-1)*Wide+Was] > 9.e5 || Cost[I*Wide+K] > 9.e5) { continue; }
				const FVector A = At[(I-1)*Wide+Was]+Up*70., Gap = At[I*Wide+K]+Up*70.-A;
				const double Through = Was == Side && K == Side ? 0. : Open(Site, A, Gap.GetSafeNormal(), Gap.Size()) < Gap.Size()-1. ? 60. : 0.;
				if (const double Now = Sum[(I-1)*Wide+Was]+.2*FMath::Abs(K-Was)+Through; Now < Best) { Best = Now; From[I*Wide+K] = Was; }
			}
			Sum[I*Wide+K] = Best+(Cost[I*Wide+K] > 9.e5 ? 0. : Cost[I*Wide+K]);
		}
	}
	double Off = 0.;
	int32 K = Side;
	for (int32 I = Num-1; I >= 0; --I) { On[I] = At[I*Wide+K]; Off += Beside*FMath::Abs(K-Side); K = From[I*Wide+K]; }
	Path = MoveTemp(On);
	UE_LOG(LogTemp, Display, TEXT("[day] in the middle of the way: %.0f cm off the line on the average over %d points"), Off/Num, Num);
}

/** Off to the best company there is within reach, on the side their faces are seen from. */
bool FSpaceCarryTake::Seek(ASpaceSite& Site, const FVector& At, const double Time)
{
	const FVector Up = Site.GetActorUpVector();
	struct FGood { double Rank; ASpaceNpc* Who; };
	TArray<FGood> Good;
	const auto There = [](const ASpaceNpc* Who) { return IsValid(Who) && !Who->IsAway() && !Who->IsOutOfIt() && !Who->IsHidden(); };
	const auto Sky = [&](const FVector& From)
	{
		int32 Free = Open(Site, From, Up, 15000.) > 14900.;
		const FVector Leans = Up.RotateAngleAxis(35., FVector::VectorPlaneProject(Site.GetActorForwardVector(), Up).GetSafeNormal());
		for (int32 Ray = 0; Ray < 8; ++Ray) { Free += Open(Site, From, Leans.RotateAngleAxis(45.*Ray, Up), 15000.) > 14900.; }
		return Free;
	};
	for (AActor* Actor : Site.Folk())
	{
		ASpaceNpc* Who = Cast<ASpaceNpc>(Actor);
		if (!There(Who)) { continue; }
		const double Off = FVector::Dist(Who->FloorPoint(), At);
		if (Off < 900. || Off > 7500. || FMath::Abs((Who->FloorPoint()-At).Dot(Up)) > 250. || Who->StreetVelocity.Size() > 25.) { continue; }
		int32 With = 0;
		for (AActor* Each : Site.Folk()) { const ASpaceNpc* Other = Cast<ASpaceNpc>(Each); With += Other != Who && There(Other) && FVector::DistSquared(Other->FloorPoint(), Who->FloorPoint()) < FMath::Square(AtCorner() ? 1000. : 400.); }
		// (Under the open sky and with people all round, or two films of it cannot be compared: the first corner was the inside of an arcade.)
		if (AtCorner() && (With < (Time < 8. ? 5 : 3) || Sky(Who->FloorPoint()+Up*150.) < (Time < 8. ? 8 : Time < 16. ? 4 : 0))) { continue; } // (where the town has no such place: the next best)
		double Rank = FMath::Min(With, AtCorner() ? 9 : 4)-Off/2600.+(Who->bHasSmartClaim && !AtCorner() ? .7 : 0.);
		if (const auto Job = FSpaceCarryErrand::Of(*Who); Job && !Job->Over()) { Rank += 1.5; }
		if (Site.Patrons() && Site.Patrons()->InLine(*Who)) { Rank += 2.5; }
		if (!Followed.IsZero() && (Who->FloorPoint()-At).GetSafeNormal().Dot(Followed) > .6) { Rank -= 6.; } // (not after the same back again)
		for (const FVector& Was : Seen) { Rank -= FVector::DistSquared(Was, Who->FloorPoint()) < 1300.*1300. ? 5. : 0.; }
		Good.Add({Rank, Who});
	}
	Good.Sort([](const FGood& A, const FGood& B) { return A.Rank > B.Rank; });
	// Of the best eight, the place that shows most people: at a size one can see what they do, with nothing before them. (A day was filmed
	// that had one planter, one wall and one screen in the middle of the picture for eight seconds each, and the town behind it.)
	struct FView { double Mark; int32 I; FVector Floor, Middle; };
	TArray<FView> Views;
	for (int32 I = 0; I < FMath::Min(8, Good.Num()); ++I)
	{
		const ASpaceNpc& Who = *Good[I].Who;
		FVector Middle = Who.FloorPoint();
		int32 Count = 1;
		for (AActor* Each : Site.Folk()) { const ASpaceNpc* Other = Cast<ASpaceNpc>(Each); if (Other != &Who && There(Other) && FVector::DistSquared(Other->FloorPoint(), Who.FloorPoint()) < 300.*300.) { Middle += Other->FloorPoint(); ++Count; } }
		Middle /= Count;
		TArray<FSpaceChaseShot::FVeil> Round;
		FSpaceChaseShot::Veils(*Site.GetWorld(), Middle, 740., Round);
		TOptional<FView> Best;
		for (int32 Turn = 0; Turn < 40; ++Turn)
		{
			const FVector Out = Who.GetActorForwardVector().RotateAngleAxis(18.*Turn, Up);
			FVector Floor;
			if (!Site.ValidateAndSnapSpawnFloor(Middle+Out*(AtCorner() ? (Turn < 20 ? 330. : 430.) : Turn < 20 ? 520. : 700.), Floor, false, true)) { continue; }
			const FVector Eye_ = Floor+Up*EyeCm, To = Middle+Up*120.-Eye_;
			if (Open(Site, Eye_, To.GetSafeNormal(), To.Size()) < To.Size()-60. || FSpaceChaseShot::Veiled(Round, Eye_, Who.FloorPoint()+Up*140.) > 0) { continue; }
			double Wall = 1.e9;
			for (int32 Ray = 0; Ray < 12; ++Ray) { Wall = FMath::Min(Wall, Open(Site, Eye_, Out.RotateAngleAxis(30.*Ray, Up), StandClear+40.)); }
			if (Wall < StandClear || (AtCorner() && Sky(Eye_) < (Time < 8. ? 8 : Time < 16. ? 4 : 0))) { continue; }
			if (Site.Folk().ContainsByPredicate([&](const TObjectPtr<AActor>& Each) { const ASpaceNpc* Other = Cast<ASpaceNpc>(Each.Get()); return There(Other) && FVector::DistSquared(Other->FloorPoint(), Floor) < 230.*230.; })) { continue; }
			double Shown = 0.;
			for (AActor* Each : Site.Folk())
			{
				const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
				if (!There(Other)) { continue; }
				const FVector Head = Other->FloorPoint()+Up*140.-Eye_;
				const double Off = Head.Size();
				if (Off < 230. || Off > 1650. || Head.GetSafeNormal().Dot(To.GetSafeNormal()) < .86 || Open(Site, Eye_, Head/Off, Off) < Off-50. || FSpaceChaseShot::Veiled(Round, Eye_, Eye_+Head) > 0) { continue; }
				Shown += (Off < 1100. ? 1. : .6)*(Other->GetActorForwardVector().Dot(Head) < 0. ? 1. : .6); // (their faces rather than their backs)
			}
			// (From before them, with something of the town behind them rather than from across the way.)
			const double Mark = Good[I].Rank*.5+1.1*FMath::Min(Shown, 6.)+Who.GetActorForwardVector().Dot(Out)*.9-FVector::Dist(Floor, At)/4000.;
			if (!Best || Mark > Best->Mark) { Best = FView{Mark, I, Floor, Middle}; }
		}
		if (Best) { Views.Add(*Best); }
	}
	// (And what one comes by on the way there counts as well: a third of one film went through empty side lanes from one full place to the next.)
	static const bool bPriorEyes = FParse::Param(FCommandLine::Get(), TEXT("PriorOpenEyes"));
	static const bool bAllTheWay = FParse::Param(FCommandLine::Get(), TEXT("WholeWay"));
	if (bAllTheWay && !bPriorEyes && !AtCorner())
	{
		for (FView& View_ : Views)
		{
			const TArray<FVector> Way = Site.Patrons() ? Site.Patrons()->RouteTo(Site, At, View_.Floor) : Site.Route(At, View_.Floor);
			if (Way.IsEmpty()) { continue; }
			double Long = 0., Full = 0.; FVector From = At;
			for (const FVector& To : Way)
			{
				const double Leg = FVector::Dist(From, To);
				int32 By = 0;
				for (AActor* Each : Site.Folk()) { const ASpaceNpc* Other = Cast<ASpaceNpc>(Each); By += There(Other) && FVector::DistSquared(Other->FloorPoint(), (From+To)*.5) < 1100.*1100.; }
				Long += Leg; Full += Leg*FMath::Min(By, 4)*.25; From = To;
			}
			if (Long > 1.) { View_.Mark += 5.*(Full/Long-1.)-Long/4000.; }
		}
	}
	Views.Sort([](const FView& A, const FView& B) { return A.Mark > B.Mark; });
	for (const FView& View_ : Views)
	{
		TArray<FVector> Way = Site.Patrons() ? Site.Patrons()->RouteTo(Site, At, View_.Floor) : Site.Route(At, View_.Floor);
		if (Way.IsEmpty()) { continue; }
		Path = {At};
		Path.Append(Way);
		if (FVector::DistSquared(Path.Last(), View_.Floor) > 100.) { Path.Add(View_.Floor); }
		// (In a film nobody wants to look at half a minute of paving: a cut, and the last few steps of the way on foot.)
		// (-WholeWay: every step of it. Whether a street is empty can only be judged by somebody who walked there: what lies ahead is made ready on the way.)
		static const bool bFilm = FParse::Param(FCommandLine::Get(), TEXT("QAFilm")) && !FParse::Param(FCommandLine::Get(), TEXT("WholeWay"));
		double Long = 0.;
		for (int32 I = 1; I < Path.Num(); ++I) { Long += FVector::Dist(Path[I-1], Path[I]); }
		if ((bFilm && Long > 1800.) || (AtCorner() && Long > 60.))
		{
			double Skip = Long-(AtCorner() ? 50. : 800.);
			while (Path.Num() > 2 && FVector::Dist(Path[0], Path[1]) < Skip) { Skip -= FVector::Dist(Path[0], Path[1]); Path.RemoveAt(0); }
			Path[0] += (Path[1]-Path[0]).GetSafeNormal()*FMath::Min(Skip, FVector::Dist(Path[0], Path[1]));
			Aside = FVector::ZeroVector; High = 0.; Fast = 60.;
			Heading = FVector::VectorPlaneProject(Path[1]-Path[0], Up).GetSafeNormal();
			Aim = FVector::VectorPlaneProject(View_.Middle-Path[0], Up).GetSafeNormal();
			if (const APlayerController* Player = Site.GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager) { Player->PlayerCameraManager->SetGameCameraCutThisFrame(); }
			UE_LOG(LogTemp, Display, TEXT("[day] cut to %.0f m further on"), (Long-800.)*.01);
		}
		InTheMiddle(Site);
		if (AtCorner()) { UE_LOG(LogTemp, Display, TEXT("[day] the corner is found at %.1f s: mark %.1f, open sky %d of 9"), Time, View_.Mark, Sky(View_.Floor+Up*EyeCm)); }
		Watch = Good[View_.I].Who; Focus = View_.Middle; Seen.Add(View_.Middle); if (Seen.Num() > 5) { Seen.RemoveAt(0); }
		Gone = 0.; Stands = 0.; Alone = 0;
		return true;
	}
	// Nobody to go to: on along the walks.
	for (int32 I = 0; I < 6 && Site.Patrons(); ++I)
	{
		const TOptional<FVector> Goal = Site.Patrons()->SomeWhere(Site, At, 18., 60., static_cast<int32>(Time*977.)+I*131);
		TArray<FVector> Way = Goal ? Site.Patrons()->RouteTo(Site, At, *Goal) : TArray<FVector>();
		if (Way.IsEmpty()) { continue; }
		Path = {At}; Path.Append(Way);
		Watch = nullptr; Gone = 0.; Stands = StandFor;
		return true;
	}
	const TArray<FVector>& Nodes = Site.NavNodes();
	for (int32 I = 0; I < 12 && !Nodes.IsEmpty(); ++I)
	{
		const FVector& Node = Nodes[(static_cast<int32>(Time*977.)+I*131)%Nodes.Num()];
		const double Off = FVector::Dist(Node, At);
		if (Off < 1800. || Off > 6000.) { continue; }
		TArray<FVector> Way = Site.Route(At, Node);
		if (Way.IsEmpty()) { continue; }
		Path = {At}; Path.Append(Way);
		Watch = nullptr; Gone = 0.; Stands = StandFor;
		return true;
	}
	return false;
}

bool FSpaceCarryTake::LookFar(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time)
{
	const FVector Up = Site.GetActorUpVector();
	if (FarWay.IsZero())
	{
		if (!Site.Townsfolk || Site.Townsfolk->Walks().IsEmpty()) { return false; }
		// Where one sees most of the walks, twenty to two hundred metres off. (The longest open line was one between two pillars, past which nobody was seen.)
		const auto& Walks = Site.Townsfolk->Walks();
		const auto Seen = [&](const FVector& From, const FVector& Way, TArray<int32>* Of)
		{
			double Sum = 0.;
			for (int32 I = 0; I < Walks.Num(); ++I)
			{
				const FVector Leg = Walks[I].Value-Walks[I].Key;
				const int32 Parts = FMath::Clamp(FMath::CeilToInt(Leg.Size()/900.), 1, 40);
				bool bAny = false;
				for (int32 K = 0; K < Parts; ++K)
				{
					const FVector To = Walks[I].Key+Leg*((K+.5)/Parts)+Up*150.-From;
					const double Off = To.Size();
					if (Off < 2000. || Off > 20000. || To.Dot(Way) < .86*Off || Open(Site, From, To/Off, Off) < Off-60.) { continue; }
					// (Not all of it far away: the nearer half is where one can tell people from posts.)
					Sum += Leg.Size()/Parts*(Off < 8000. ? 1.6 : 1.); bAny = true;
				}
				if (bAny && Of) { Of->Add(I); }
			}
			return Sum;
		};
		double Best = 0.;
		for (const auto& Line : Walks)
		{
			if (FVector::DistSquared(Line.Key, Path[0]) > 15000.*15000.) { continue; }
			for (const bool bBack : {false, true})
			{
				const FVector From = (bBack ? Line.Value : Line.Key)+Up*EyeCm, Way = FVector::VectorPlaneProject(bBack ? Line.Key-Line.Value : Line.Value-Line.Key, Up).GetSafeNormal();
				if (Way.IsNearlyZero()) { continue; }
				// (Nothing big right before the eye.)
				double Near = 1.e5;
				for (const double Turn : {-24., -12., 0., 12., 24.}) { Near = FMath::Min(Near, Open(Site, From, Way.RotateAngleAxis(Turn, Up), 1200.)); }
				if (Near < 450.) { continue; }
				if (const double Sum = Seen(From, Way, nullptr); Sum > Best) { Best = Sum; FarEye = From; FarWay = Way; }
			}
		}
		if (FarWay.IsZero()) { return false; }
		TArray<int32> Of;
		Seen(FarEye, FarWay, &Of);
		Site.Townsfolk->FarAlong(Site, Of);
		UE_LOG(LogTemp, Display, TEXT("[far look] a place one sees %.0f m of walks from, on %d of %d ways"), Best*.01, Of.Num(), Walks.Num());
	}
	double TurnBy = 0.;
	// (-DayPace=550: at a run down that street, till something stands before one: are the far people ready in time?)
	static const double Runs = [] { double P = 0.; FParse::Value(FCommandLine::Get(), TEXT("DayPace="), P); return FMath::Clamp(P, 0., 6000.); }();
	if (Runs > 0.)
	{
		static const FVector Began = FarEye;
		static const double Most = FMath::Max(0., Open(Site, Began, FarWay, 14000.)-250.);
		// (-DayTurns: a stop where most people are, round on the heel and back, twice: who is there behind one, and do they go about their day?)
		static const bool bTurns = FParse::Param(FCommandLine::Get(), TEXT("DayTurns"));
		static double Stopped = -1.;
		if (bTurns && Stopped < 0. && Time > 4.)
		{
			int32 By = 0;
			for (AActor* Each : Site.Folk()) { const ASpaceNpc* Who = Cast<ASpaceNpc>(Each); By += IsValid(Who) && !Who->IsAway() && FVector::DistSquared(Who->FloorPoint(), FarEye) < 1500.*1500.; }
			if (By >= 11 || Runs*(Time-2.) > .6*Most) { Stopped = Time; UE_LOG(LogTemp, Display, TEXT("[turns] stops at %.2f s, %d people within 15 m"), Time, By); }
		}
		constexpr double Pause = 15.;
		const double Stood = Stopped < 0. ? -1. : Time-Stopped;
		FarEye = Began+FarWay*FMath::Min(Most, Runs*FMath::Max(0., Time-2.-(Stopped < 0. ? 0. : FMath::Min(Stood, Pause))));
		if (Stood >= 0. && Stood < Pause)
		{
			const auto Round = [Stood](const double From) { return FMath::SmoothStep(From, From+.45, Stood); };
			TurnBy = 180.*(Round(1.)-Round(4.5)+Round(8.)-Round(11.5));
		}
	}
	Walker.SetActorLocation(FarEye-Up*(EyeCm-Walker.GetSimpleCollisionHalfHeight()-2.));
	// Twelve seconds as one sees it, twelve from four times nearer, twelve turning slowly to and fro (what smears does so then), and again.
	// (-FarLookWide: only as one sees it, the changes from near by with -FarNear=9.)
	static const bool bWide = FParse::Param(FCommandLine::Get(), TEXT("FarLookWide"));
	const double In = bWide ? 0. : FMath::Fmod(FMath::Max(0., Time), 36.);
	const float Field = In >= 12. && In < 24. ? 17.f : 66.f;
	const FVector Look = (FarWay.RotateAngleAxis(In < 24. ? TurnBy : 14.*FMath::Sin((In-24.)/12.*UE_DOUBLE_TWO_PI), Up)-Up*.02).GetSafeNormal();
	SpaceReviewCamera::Track(Camera, Walker, [Eye_=FarEye, Up, Look, Field](ACameraActor& Lens, ASpaceCharacter&)
	{
		Lens.SetActorLocationAndRotation(Eye_, FRotationMatrix::MakeFromXZ(Look, Up).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(Field);
	});
	if (Time > FarSaid+1.)
	{
		FarSaid = Time;
		UE_LOG(LogTemp, Display, TEXT("[far look] %.0f s, %s: game %.1f ms, render thread %.1f ms, graphics card %.1f ms"), Time, In < 12. ? TEXT("wide") : In < 24. ? TEXT("near") : TEXT("turning"),
			FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
	}
	return true;
}

/**
 * -DayPath=<height>:<x>:<y>:<turn>:<x>:<y>:<turn>...: a way laid down beforehand, in the plan's metres, with how far aside one looks on the way to each
 * point (degrees, to the left positive). The walk of its own goes where the people are, so two films of it never took the same way and could not be compared.
 */
static const TArray<FVector>& Laid(double& High)
{
	static double Z = 0.;
	static const TArray<FVector> Points = []
	{
		FString Said; TArray<FString> Parts; TArray<FVector> Out;
		if (!FParse::Value(FCommandLine::Get(), TEXT("DayPath="), Said) || Said.ParseIntoArray(Parts, TEXT(":")) < 7 || Parts.Num()%3 != 1) { return Out; }
		Z = FCString::Atod(*Parts[0]);
		for (int32 I = 1; I+2 < Parts.Num(); I += 3) { Out.Add(FVector(FCString::Atod(*Parts[I]), FCString::Atod(*Parts[I+1]), FCString::Atod(*Parts[I+2]))); }
		return Out;
	}();
	High = Z;
	return Points;
}

void FSpaceCarryTake::StepDay(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt)
{
	const FVector Up = Site.GetActorUpVector();
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	if (!Goer.IsValid())
	{
		Goer = &Walker;
		Walker.SetActorEnableCollision(false);
		FSpaceDailyLife::bNobodyThere = true;
		Path = {Walker.GetActorLocation()-Up*Walker.GetSimpleCollisionHalfHeight()};
		Stands = StandFor;
		double Hour = 12.2;
		FParse::Value(FCommandLine::Get(), TEXT("DayHour="), Hour);
		Site.SetSiteTimeOfDayHours(Hour);
		Csv = TEXT("time,hour,within_60m,talking,walking,selling,seated,busy,laden,twins,close,wanted,on_street,in_picture,tall,frame_ms,gpu_ms,wall_cm,person_cm,at_x_m,at_y_m,at_z_m,looks_x,looks_y,film_frame,stroll,look,buy,talk,work,carry,rest,idle,bag,free_hands,kinds\n");
	}
	static const bool bFar = FParse::Param(FCommandLine::Get(), TEXT("FarLook"));
	if (bFar) { LookFar(Site, Walker, Camera, Time); return; }
	double LaidZ = 0.;
	const TArray<FVector>& Lays = Laid(LaidZ);
	const bool bLaid = !Lays.IsEmpty();
	if (bLaid && Path.Num() != Lays.Num())
	{
		Path.Reset();
		for (const FVector& Each : Lays) { Path.Add(Site.ToWorld(FVector(Each.X, Each.Y, LaidZ))); }
		Gone = 0.; Watch = nullptr;
	}
	// Where along the way the feet are.
	double Left = Gone, Long = 0.;
	FVector At = Path[0], Way = Heading.IsZero() ? Base.GetUnitAxis(EAxis::X)*-1. : Heading, On = At;
	for (int32 I = 1; I < Path.Num(); ++I)
	{
		const FVector Leg = Path[I]-Path[I-1];
		const double Each = Leg.Size();
		if (Each > 1. && Gone >= Long && Gone <= Long+Each+.01) { At = Path[I-1]+Leg*((Gone-Long)/Each); }
		if (Each > 1. && Gone+420. >= Long) { On = Path[I-1]+Leg*FMath::Min(1., (Gone+420.-Long)/Each); }
		Long += Each;
	}
	if (Path.Num() > 1 && Gone >= Long-.01) { At = On = Path.Last(); }
	const bool bThere = Gone >= Long-1.;
	// -DayTrace=<file>: every thread's work of twelve seconds in the middle of the town, for Unreal Insights.
	static const FString TraceTo = [] { FString File; FParse::Value(FCommandLine::Get(), TEXT("DayTrace="), File); return File; }();
	if (!TraceTo.IsEmpty() && GEngine && Traced < 2 && Time > (Traced ? 72. : 60.))
	{
		GEngine->Exec(Site.GetWorld(), TEXT("stat namedevents"));
		GEngine->Exec(Site.GetWorld(), Traced++ ? TEXT("Trace.Stop") : *FString::Printf(TEXT("Trace.File %s cpu,frame"), *TraceTo));
		UE_LOG(LogTemp, Display, TEXT("[day] trace %s at %.1f s"), Traced == 1 ? TEXT("begun") : TEXT("ended"), Time);
	}
	if (Time > 0.)
	{
		// Somebody's back before the lens: for four seconds, and then another way.
		const bool bBack = !bLaid && !bThere && Site.Folk().ContainsByPredicate([&](const TObjectPtr<AActor>& Each)
		{
			const ASpaceNpc* Who = Cast<ASpaceNpc>(Each.Get());
			if (!IsValid(Who) || Who->IsAway()) { return false; }
			const FVector To = FVector::VectorPlaneProject(Who->FloorPoint()-At-Aside, Up);
			return To.Size() < 1000. && To.GetSafeNormal().Dot(Aim) > .93 && Who->StreetVelocity.Size() > 50. && Who->GetActorForwardVector().Dot(Aim) > .75;
		});
		Behind = bBack ? Behind+Dt : FMath::Max(0., Behind-.5*Dt);
		if (Behind > 4.)
		{
			Behind = 0.; Followed = Heading; Fast = 0.;
			const bool bElse = Seek(Site, At, Time);
			Followed = FVector::ZeroVector;
			if (bElse) { return; }
		}
		if (!bThere)
		{
			// Off gently, and gently to a stand.
			// (-DayPace=550: at a run, to see whether the far people are ready in time.)
			static const double Goes = [] { double P = Pace; FParse::Value(FCommandLine::Get(), TEXT("DayPace="), P); return FMath::Clamp(P, 20., 6000.); }();
			Fast = FMath::FInterpConstantTo(Fast, FMath::Min(Goes, 22.+1.1*(Long-Gone)), Dt, 110.*Goes/Pace);
			const double Step = FMath::Min(Fast*Dt, Long-Gone);
			Gone += Step; Whole += Step;
		}
		else
		{
			Fast = 0.;
			if (bLaid || (AtCorner() && !Seen.IsEmpty())) {}
			else if ((Stands += Dt) > StandFor || (Alone > 2 && Stands > 3.) || (Watch.IsValid() && FVector::Dist(Watch->FloorPoint(), Focus) > 700. && Stands > 2.)) { Seek(Site, At, Time); }
		}
	}
	// Clear of the walls and of whoever comes by: aside, not through them.
	const FVector Bare = At+Up*EyeCm;
	FVector Push = FVector::ZeroVector;
	for (int32 Ray = 0; Ray < 16; ++Ray)
	{
		const FVector Out = Base.GetUnitAxis(EAxis::X).RotateAngleAxis(22.5*Ray, Up);
		const double Off = Open(Site, Bare+Aside, Out, StandClear+30.);
		Push -= Out*FMath::Max(0., StandClear+30.-Off)*.7;
	}
	double Person = 1.e4;
	for (AActor* Actor : Site.Folk())
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor);
		if (!IsValid(Who) || Who->IsAway()) { continue; }
		const FVector Gap = FVector::VectorPlaneProject(At+Aside-Who->FloorPoint(), Up);
		const double Off = Gap.Size();
		Person = FMath::Min(Person, Off);
		if (Off < 280.) { Push += Gap.GetSafeNormal(UE_SMALL_NUMBER, Up^Way)*(280.-Off); }
	}
	if (bLaid) { Push = Aside = FVector::ZeroVector; } // (nor round anybody: that would be another way again)
	Aside = FMath::VInterpTo(Aside, (Aside*.98+Push).GetClampedToMaxSize(190.), static_cast<float>(Dt), 1.6f);
	{
		// (Never through a wall to get out of somebody's way.)
		const double Far = Aside.Size();
		if (Far > 1.) { Aside = Aside.GetSafeNormal()*FMath::Min(Far, FMath::Max(0., Open(Site, Bare, Aside.GetSafeNormal(), Far+60.)-60.)); }
	}
	FHitResult Under;
	FVector Feet = At+Aside;
	{
		FCollisionQueryParams Query(FName(TEXT("CarryDay")), true, &Walker);
		FCollisionResponseParams Built;
		Built.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		if (Site.GetWorld()->LineTraceSingleByChannel(Under, Feet+Up*110., Feet-Up*160., ECC_Visibility, Query, Built)) { Feet = Under.ImpactPoint; }
	}
	High = High == 0. ? (Feet-Base.GetLocation()).Dot(Up) : FMath::FInterpTo(High, (Feet-Base.GetLocation()).Dot(Up), Dt, 4.);
	Feet += Up*(High-(Feet-Base.GetLocation()).Dot(Up));
	const FVector Eye_ = Feet+Up*EyeCm;
	Walker.SetActorLocation(Feet+Up*(Walker.GetSimpleCollisionHalfHeight()+2.));

	// Ahead while walking, with an eye on whoever they come to; at them once there.
	const FVector Ahead = FVector::VectorPlaneProject(On-At, Up);
	if (Ahead.Size() > 40.) { Heading = Ahead.GetSafeNormal(); }
	FVector Want = Heading.IsZero() ? Way : Heading;
	Want = (Want-Up*.05).GetSafeNormal();
	if (const ASpaceNpc* Who = Watch.Get(); Who && bThere)
	{
		// (Whom they stopped for has gone behind a pillar: a second later they look down the street again. The film stared at the pillar.)
		const FVector To = Who->FloorPoint()+Up*130.-Eye_;
		HidFor = Open(Site, Eye_, To.GetSafeNormal(), To.Size()) < To.Size()-70. ? HidFor+Dt : 0.;
		if (HidFor > .8) { HidFor = 0.; Watch.Reset(); Stands = FMath::Max(Stands, StandFor-2.5); }
	}
	if (const ASpaceNpc* Who = Watch.Get())
	{
		const FVector To = Who->FloorPoint()*.5+Focus*.5+Up*108.-Eye_;
		// (Not at them through the houses.)
		const double Near = bThere || Open(Site, Eye_, To.GetSafeNormal(), To.Size()) > To.Size()-80. ? 1.-FMath::SmoothStep(700., 1700., To.Size()) : 0.;
		Want = FMath::Lerp(Want, To.GetSafeNormal(), bThere ? 1. : Near).GetSafeNormal(UE_SMALL_NUMBER, Want);
	}
	// Nobody walks along looking at a wall two metres off: where that is all there is ahead, to the side that is open. (A film of a market had one for ten seconds on end.)
	static const bool bPriorWalls = FParse::Param(FCommandLine::Get(), TEXT("PriorWallLook"));
	// (A column in one half of the picture is a wall as well.)
	static const bool bPriorHalf = FParse::Param(FCommandLine::Get(), TEXT("PriorLane"));
	const auto Bare_ = [&](const FVector& To)
	{
		double Sum = 0.;
		for (const double Turn : {-14., 0., 14.}) { Sum += Open(Site, Eye_, To.RotateAngleAxis(Turn, Up), 1500.); }
		if (bPriorHalf) { return Sum/3.; }
		for (const double Turn : {-27., 27.}) { Sum += Open(Site, Eye_, To.RotateAngleAxis(Turn, Up), 1500.); }
		return Sum/5.;
	};
	if (!bPriorWalls && !(Watch.IsValid() && bThere) && Bare_(Want) < (bPriorHalf ? 800. : 900.))
	{
		double Best = Bare_(Want)+150.;
		FVector Else = Want;
		// (At the end of a way, before a wall, whoever stops there turns right round to the street.)
		const bool bStops = bThere || Long-Gone < 150.;
		for (const double Turn : {25., -25., 50., -50., 80., -80., 110., -110., 150., -150., 180.})
		{
			if (FMath::Abs(Turn) > 115. && !bStops) { continue; }
			const FVector To = Want.RotateAngleAxis(Turn, Up);
			// (What they turned to stays unless something is clearly better: no looking to and fro.)
			const double Mark = Bare_(To)-2.*FMath::Abs(Turn)+(Aim.IsZero() ? 0. : 240.*Aim.Dot(To));
			if (Mark > Best) { Best = Mark; Else = To; }
		}
		Want = Else;
	}
	// And they look at what goes on, like anybody who comes through a market: ahead if there are people, else to where they are.
	static const bool bPriorEyes = FParse::Param(FCommandLine::Get(), TEXT("PriorOpenEyes"));
	if (!bPriorEyes && !AtCorner() && !(Watch.IsValid() && bThere))
	{
		if ((LooksFor -= Dt) <= 0.)
		{
			LooksFor = .4;
			TArray<FVector, TInlineAllocator<32>> Faces;
			for (AActor* Each : Site.Folk())
			{
				const ASpaceNpc* Who = Cast<ASpaceNpc>(Each);
				if (!IsValid(Who) || Who->IsAway() || Who->IsHidden()) { continue; }
				const FVector To = Who->FloorPoint()+Up*140.-Eye_;
				const double Off = To.Size();
				if (Off > 250. && Off < 1600. && Open(Site, Eye_, To/Off, Off) > Off-50.) { Faces.Add(FVector::VectorPlaneProject(To, Up).GetSafeNormal()); }
			}
			const auto Shown = [&](const FVector& To) { int32 Sum = 0; for (const FVector& Each : Faces) { Sum += Each.Dot(To) > .86; } return FMath::Min(Sum, 5); };
			const FVector Flat = FVector::VectorPlaneProject(Want, Up).GetSafeNormal();
			double Best = Shown(Flat)+1.2;
			LooksTo = FVector::ZeroVector;
			for (const double Turn : {20., -20., 40., -40., 60., -60., 80., -80., 120., -120., 160., -160.})
			{
				if (FMath::Abs(Turn) > 85. && !bThere) { continue; }
				const FVector To = Flat.RotateAngleAxis(Turn, Up);
				const double Mark = Shown(To)-.012*FMath::Abs(Turn)+.9*FMath::Max(0., Aim.Dot(To));
				if (Mark > Best) { Best = Mark; LooksTo = To; }
			}
		}
		if (!LooksTo.IsZero()) { Want = (LooksTo-Up*.05).GetSafeNormal(); }
	}
	if (bLaid)
	{
		double Till = 0.;
		int32 Leg = 1;
		for (; Leg < Path.Num()-1; ++Leg) { Till += FVector::Dist(Path[Leg-1], Path[Leg]); if (Gone < Till-60.) { break; } }
		const FVector Goes = FVector(Lays[Leg].X-Lays[Leg-1].X, Lays[Leg].Y-Lays[Leg-1].Y, 0.).GetSafeNormal();
		Want = (Site.ToWorldDirection(Goes.RotateAngleAxis(Lays[Leg].Z, FVector::UpVector))-Up*.05).GetSafeNormal();
	}
	if (Aim.IsZero()) { Aim = Want; }
	else
	{
		// Round, as a head turns. (Straight from the one to the other, a half turn went through the ground.)
		const FVector Has = FVector::VectorPlaneProject(Aim, Up).GetSafeNormal(UE_SMALL_NUMBER, Heading), Goes = FVector::VectorPlaneProject(Want, Up).GetSafeNormal(UE_SMALL_NUMBER, Has);
		const double Off = FMath::RadiansToDegrees(FMath::Atan2(FVector::CrossProduct(Has, Goes).Dot(Up), Has.Dot(Goes)));
		const double Rise = FMath::Lerp(FMath::Asin(FMath::Clamp(Aim.Dot(Up), -1., 1.)), FMath::Asin(FMath::Clamp(Want.Dot(Up), -1., 1.)), FMath::Min(1., 1.7*Dt));
		Aim = Has.RotateAngleAxis(FMath::Clamp(Off*FMath::Min(1., 1.9*Dt), -95.*Dt, 95.*Dt), Up)*FMath::Cos(Rise)+Up*FMath::Sin(Rise);
	}
	// -WhipTurn: every six seconds round to what is behind, in a third of a second, and two seconds later back again: is anybody caught in an old pose?
	static const bool bWhip = FParse::Param(FCommandLine::Get(), TEXT("WhipTurn"));
	FVector Look_ = Aim;
	if (bWhip && Time > 4.)
	{
		const double In = FMath::Fmod(Time, 6.);
		Look_ = Aim.RotateAngleAxis(180.*(FMath::Clamp(In/.33, 0., 1.)-FMath::Clamp((In-2.33)/.33, 0., 1.)), Up);
	}
	SpaceReviewCamera::Track(Camera, Walker, [Eye_, Up, Look=Look_](ACameraActor& Lens, ASpaceCharacter&)
	{
		Lens.SetActorLocationAndRotation(Eye_, FRotationMatrix::MakeFromXZ(Look, Up).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(66.f);
	});

	// Once a second: how many there are, and how many of them one sees.
	if (Time <= 0. || Time < CountAt) { return; }
	CountAt = Time+1.;
	++Rows;
	const FSpaceTownsfolk::FNear Near = FSpaceTownsfolk::Near(Site, Eye_, 6000.);
	int32 Pictured = 0, Tall = 0, Row[8] = {}, Bags = 0, Free = 0;
	TSet<int32> Kinds;
	// (Of 66 degrees across, sixteen to nine: who takes up at least 8 % of the picture's height, and is to be seen.)
	const FVector Right = (Up^Aim).GetSafeNormal(), Over = Aim^Right;
	const double Wide = FMath::Tan(FMath::DegreesToRadians(33.)), Flat = Wide*9./16.;
	for (AActor* Actor : Site.Folk())
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor);
		if (!IsValid(Who) || Who->IsAway() || !Who->HasAppearance()) { continue; }
		const FVector To = Who->FloorPoint()+Up*130.-Eye_;
		const double Deep = To.Dot(Aim);
		if (Deep > 60. && 178.*Who->GetActorScale3D().Z/(2.*Deep*Flat) > .08 && FMath::Abs(To.Dot(Right)) < Deep*Wide && FMath::Abs(To.Dot(Over)) < Deep*Flat && Open(Site, Eye_, To.GetSafeNormal(), To.Size()) > To.Size()-50.) { ++Tall; }
		if (To.Size() > 6000. || To.GetSafeNormal().Dot(Aim) < .84) { continue; }
		if (Open(Site, Eye_, To.GetSafeNormal(), To.Size()) > To.Size()-50.)
		{
			++Pictured;
			// (What one sees them do: a street of porters was full, and all alike.)
			const auto Job = FSpaceCarryErrand::Of(*Who);
			const FSpaceDailyLife* Life = FSpaceDailyLife::Of(*Who);
			const auto Act = Life ? Life->Act() : SpaceDaily::EAct::None;
			const auto Has = [&](const int32 Hand) { return Life && Life->Shown().Shown.Item[Hand] == SpaceDaily::EItem::Bag; };
			const int32 Does = static_cast<int32>(FSpaceTownsfolk::Does(*Who));
			const bool bLoad = Job && !Job->Over();
			++Row[Does]; Bags += Has(0) || Has(1);
			Free += Does == 0 && Life && Life->Shown().Shown.Item[0] == SpaceDaily::EItem::None && Life->Shown().Shown.Item[1] == SpaceDaily::EItem::None;
			Kinds.Add(bLoad ? 1000+static_cast<int32>(Job->What()) : 2000+100*Does+static_cast<int32>(Act));
		}
		if (const auto Job = FSpaceCarryErrand::Of(*Who); Job && !Job->Over()) { Laden.Add(Who->GetUniqueID()); }
	}
	for (int32 I = 0; I < 8; ++I) { Doing[I] += Row[I]; }
	Bagged += Bags; EmptyHands += Free;
	if (Pictured >= 4) { Unlike += static_cast<double>(Kinds.Num())/Pictured; ++UnlikeRows; }
	double Wall = 1.e4;
	for (int32 Ray = 0; Ray < 16; ++Ray) { Wall = FMath::Min(Wall, Open(Site, Eye_, Heading.IsZero() ? Way.RotateAngleAxis(22.5*Ray, Up) : Heading.RotateAngleAxis(22.5*Ray, Up), 1000.)); }
	Alone = Tall < 2 ? Alone+1 : 0;
	Seen8 += Tall; Bare8 = Tall ? 0 : Bare8+1; Longest8 = FMath::Max(Longest8, Bare8);
	Watched += Pictured; Counted += Near.All; Tight += Wall < 100. || Person < 100.; Empty += Pictured == 0;
	// (Where that is, in the plan's own metres, and which way they look: so that a dark corner is found by its place.)
	const auto InPlan = [&](const FVector& World) { return Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(World), true); };
	const FVector PlanAt = InPlan(Eye_), PlanWay = (InPlan(Eye_+Aim*100.)-PlanAt).GetSafeNormal();
	Csv += FString::Printf(TEXT("%.1f,%.2f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.1f,%.1f,%.0f,%.0f,%.1f,%.1f,%.1f,%.2f,%.2f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n"), Time, Site.GetSiteTimeOfDayHours(), Near.All, Near.Talking, Near.Walking, Near.Selling, Near.Seated, Near.Busy, Near.Laden, Near.Twins, Near.Close,
		Site.Townsfolk ? Site.Townsfolk->Wanted : 0, Site.Townsfolk ? Site.Townsfolk->OnStreet : 0, Pictured, Tall, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), Wall, Person, PlanAt.X, PlanAt.Y, PlanAt.Z, PlanWay.X, PlanWay.Y, FMath::RoundToInt(Time/FMath::Max(Dt, .001)), Row[0], Row[1], Row[2], Row[3], Row[4], Row[5], Row[6], Row[7], Bags, Free, Kinds.Num());
}

bool FSpaceCarryTake::FinishDay(const FString& ShotDir, FString& Note)
{
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / TEXT("day_824.csv")));
	const double Each = FMath::Max(Rows, 1), Seen = FMath::Max(Watched, 1.);
	Note = FString::Printf(TEXT("taller than 8 percent of the picture %.1f on the average, longest without any %d s; within 60 m %.1f, in the picture at any size %.1f, seconds with nobody in it %d of %d, seconds too near a wall or a person %d, with a load %d, walked %.0f m; of a hundred seen %.0f stroll (%.0f with empty hands), %.0f look at goods, %.0f buy, %.0f talk, %.0f work, %.0f carry, %.0f rest or see to something of their own, %.0f only stand; %.0f have a bag; %.2f different things for each one seen"),
		Seen8/Each, Longest8, Counted/Each, Watched/Each, Empty, Rows, Tight, Laden.Num(), Whole*.01, 100.*Doing[0]/Seen, 100.*EmptyHands/Seen, 100.*Doing[1]/Seen, 100.*Doing[2]/Seen, 100.*Doing[3]/Seen, 100.*Doing[4]/Seen, 100.*Doing[5]/Seen, 100.*Doing[6]/Seen, 100.*Doing[7]/Seen, 100.*Bagged/Seen, Unlike/FMath::Max(UnlikeRows, 1));
	return Counted/Each >= 12. && Seen8/Each >= 4. && Longest8 <= 3;
}
