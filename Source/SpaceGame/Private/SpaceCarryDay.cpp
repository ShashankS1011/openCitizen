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
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "SpaceQuarterPatrons.h"
#include "SpaceTownsfolk.h"

/** The day walk (-CarryDay): on foot along the town's walks to whoever is there, a stop a few steps off them, and on to the next. */
namespace SpaceCarryDay
{
	constexpr double EyeCm = 170., StandClear = 150., Pace = 135., StandFor = 8.;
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

/** Off to the best company there is within reach, on the side their faces are seen from. */
bool FSpaceCarryTake::Seek(ASpaceSite& Site, const FVector& At, const double Time)
{
	const FVector Up = Site.GetActorUpVector();
	struct FGood { double Rank; ASpaceNpc* Who; };
	TArray<FGood> Good;
	const auto There = [](const ASpaceNpc* Who) { return IsValid(Who) && !Who->IsAway() && !Who->IsOutOfIt() && !Who->IsHidden(); };
	for (AActor* Actor : Site.Folk())
	{
		ASpaceNpc* Who = Cast<ASpaceNpc>(Actor);
		if (!There(Who)) { continue; }
		const double Off = FVector::Dist(Who->FloorPoint(), At);
		if (Off < 900. || Off > 7500. || FMath::Abs((Who->FloorPoint()-At).Dot(Up)) > 250. || Who->StreetVelocity.Size() > 25.) { continue; }
		int32 With = 0;
		for (AActor* Each : Site.Folk()) { const ASpaceNpc* Other = Cast<ASpaceNpc>(Each); With += Other != Who && There(Other) && FVector::DistSquared(Other->FloorPoint(), Who->FloorPoint()) < 400.*400.; }
		double Rank = FMath::Min(With, 4)-Off/2600.+(Who->bHasSmartClaim ? .7 : 0.);
		if (const auto Job = FSpaceCarryErrand::Of(*Who); Job && !Job->Over()) { Rank += 1.5; }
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
			if (!Site.ValidateAndSnapSpawnFloor(Middle+Out*(Turn < 20 ? 520. : 700.), Floor, false, true)) { continue; }
			const FVector Eye_ = Floor+Up*EyeCm, To = Middle+Up*120.-Eye_;
			if (Open(Site, Eye_, To.GetSafeNormal(), To.Size()) < To.Size()-60. || FSpaceChaseShot::Veiled(Round, Eye_, Who.FloorPoint()+Up*140.) > 0) { continue; }
			double Wall = 1.e9;
			for (int32 Ray = 0; Ray < 12; ++Ray) { Wall = FMath::Min(Wall, Open(Site, Eye_, Out.RotateAngleAxis(30.*Ray, Up), StandClear+40.)); }
			if (Wall < StandClear) { continue; }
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
	Views.Sort([](const FView& A, const FView& B) { return A.Mark > B.Mark; });
	for (const FView& View_ : Views)
	{
		TArray<FVector> Way = Site.Patrons() ? Site.Patrons()->RouteTo(Site, At, View_.Floor) : Site.Route(At, View_.Floor);
		if (Way.IsEmpty()) { continue; }
		Path = {At};
		Path.Append(Way);
		if (FVector::DistSquared(Path.Last(), View_.Floor) > 100.) { Path.Add(View_.Floor); }
		// (In a film nobody wants to look at half a minute of paving: a cut, and the last few steps of the way on foot.)
		static const bool bFilm = FParse::Param(FCommandLine::Get(), TEXT("QAFilm"));
		double Long = 0.;
		for (int32 I = 1; I < Path.Num(); ++I) { Long += FVector::Dist(Path[I-1], Path[I]); }
		if (bFilm && Long > 1800.)
		{
			double Skip = Long-800.;
			while (Path.Num() > 2 && FVector::Dist(Path[0], Path[1]) < Skip) { Skip -= FVector::Dist(Path[0], Path[1]); Path.RemoveAt(0); }
			Path[0] += (Path[1]-Path[0]).GetSafeNormal()*FMath::Min(Skip, FVector::Dist(Path[0], Path[1]));
			Aside = FVector::ZeroVector; High = 0.; Fast = 60.;
			Heading = FVector::VectorPlaneProject(Path[1]-Path[0], Up).GetSafeNormal();
			Aim = FVector::VectorPlaneProject(View_.Middle-Path[0], Up).GetSafeNormal();
			if (const APlayerController* Player = Site.GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager) { Player->PlayerCameraManager->SetGameCameraCutThisFrame(); }
			UE_LOG(LogTemp, Display, TEXT("[day] cut to %.0f m further on"), (Long-800.)*.01);
		}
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
		Csv = TEXT("time,hour,within_60m,talking,walking,selling,seated,busy,laden,twins,close,wanted,on_street,in_picture,tall,frame_ms,gpu_ms,wall_cm,person_cm\n");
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
		const bool bBack = !bThere && Site.Folk().ContainsByPredicate([&](const TObjectPtr<AActor>& Each)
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
			Fast = FMath::FInterpConstantTo(Fast, FMath::Min(Pace, 22.+1.1*(Long-Gone)), Dt, 110.);
			const double Step = FMath::Min(Fast*Dt, Long-Gone);
			Gone += Step; Whole += Step;
		}
		else
		{
			Fast = 0.;
			if ((Stands += Dt) > StandFor || (Alone > 2 && Stands > 3.) || (Watch.IsValid() && FVector::Dist(Watch->FloorPoint(), Focus) > 700. && Stands > 2.)) { Seek(Site, At, Time); }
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
	if (const ASpaceNpc* Who = Watch.Get())
	{
		const FVector To = Who->FloorPoint()*.5+Focus*.5+Up*108.-Eye_;
		// (Not at them through the houses.)
		const double Near = bThere || Open(Site, Eye_, To.GetSafeNormal(), To.Size()) > To.Size()-80. ? 1.-FMath::SmoothStep(700., 1700., To.Size()) : 0.;
		Want = FMath::Lerp(Want, To.GetSafeNormal(), bThere ? 1. : Near).GetSafeNormal(UE_SMALL_NUMBER, Want);
	}
	// Nobody walks along looking at a wall two metres off: where that is all there is ahead, to the side that is open. (A film of a market had one for ten seconds on end.)
	static const bool bPriorWalls = FParse::Param(FCommandLine::Get(), TEXT("PriorWallLook"));
	const auto Bare_ = [&](const FVector& To) { double Sum = 0.; for (const double Turn : {-14., 0., 14.}) { Sum += Open(Site, Eye_, To.RotateAngleAxis(Turn, Up), 900.); } return Sum/3.; };
	if (!bPriorWalls && !(Watch.IsValid() && bThere) && Bare_(Want) < 420.)
	{
		double Best = Bare_(Want)+150.;
		FVector Else = Want;
		for (const double Turn : {25., -25., 50., -50., 80., -80., 110., -110.})
		{
			const FVector To = Want.RotateAngleAxis(Turn, Up);
			// (What they turned to stays unless something is clearly better: no looking to and fro.)
			const double Mark = Bare_(To)-1.6*FMath::Abs(Turn)+(Aim.IsZero() ? 0. : 160.*Aim.Dot(To));
			if (Mark > Best) { Best = Mark; Else = To; }
		}
		Want = Else;
	}
	Aim = Aim.IsZero() ? Want : FMath::VInterpTo(Aim, Want, static_cast<float>(Dt), 1.7f).GetSafeNormal(UE_SMALL_NUMBER, Want);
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
	int32 Pictured = 0, Tall = 0;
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
		Pictured += Open(Site, Eye_, To.GetSafeNormal(), To.Size()) > To.Size()-50.;
		if (const auto Job = FSpaceCarryErrand::Of(*Who); Job && !Job->Over()) { Laden.Add(Who->GetUniqueID()); }
	}
	double Wall = 1.e4;
	for (int32 Ray = 0; Ray < 16; ++Ray) { Wall = FMath::Min(Wall, Open(Site, Eye_, Heading.IsZero() ? Way.RotateAngleAxis(22.5*Ray, Up) : Heading.RotateAngleAxis(22.5*Ray, Up), 1000.)); }
	Alone = Tall < 2 ? Alone+1 : 0;
	Seen8 += Tall; Bare8 = Tall ? 0 : Bare8+1; Longest8 = FMath::Max(Longest8, Bare8);
	Watched += Pictured; Counted += Near.All; Tight += Wall < 100. || Person < 100.; Empty += Pictured == 0;
	Csv += FString::Printf(TEXT("%.1f,%.2f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.1f,%.1f,%.0f,%.0f\n"), Time, Site.GetSiteTimeOfDayHours(), Near.All, Near.Talking, Near.Walking, Near.Selling, Near.Seated, Near.Busy, Near.Laden, Near.Twins, Near.Close,
		Site.Townsfolk ? Site.Townsfolk->Wanted : 0, Site.Townsfolk ? Site.Townsfolk->OnStreet : 0, Pictured, Tall, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), Wall, Person);
}

bool FSpaceCarryTake::FinishDay(const FString& ShotDir, FString& Note)
{
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / TEXT("day_824.csv")));
	const double Each = FMath::Max(Rows, 1);
	Note = FString::Printf(TEXT("taller than 8 percent of the picture %.1f on the average, longest without any %d s; within 60 m %.1f, in the picture at any size %.1f, seconds with nobody in it %d of %d, seconds too near a wall or a person %d, with a load %d, walked %.0f m"),
		Seen8/Each, Longest8, Counted/Each, Watched/Each, Empty, Rows, Tight, Laden.Num(), Whole*.01);
	return Counted/Each >= 12. && Seen8/Each >= 4. && Longest8 <= 5;
}
