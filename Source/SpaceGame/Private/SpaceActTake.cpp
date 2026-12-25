#include "SpaceActTake.h"
#include "SpaceAnimInstance.h"
#include "SpaceFightWhy.h"
#include "RenderCore.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "PlanetActor.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceCoverMind.h"
#include "SpaceFactions.h"
#include "SpaceFightActs.h"
#include "SpaceFightCharge.h"
#include "SpaceFightCost.h"
#include "SpaceGameMode.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace
{
	using F = FSpaceFightActs;
	const TPair<int32, const TCHAR*> ActNames[] = {{F::Reeled, TEXT("staggered")}, {F::WentDown, TEXT("thrown down")}, {F::GotUp, TEXT("got up")}, {F::Threw, TEXT("threw")}, {F::RanFrom, TEXT("ran from a charge")},
		{F::Ducked, TEXT("ducked")}, {F::Vaulted, TEXT("vaulted")}, {F::Hauled, TEXT("hauled")}, {F::Tended, TEXT("tended")}, {F::Signed, TEXT("signed")}, {F::Clutched, TEXT("clutched")}, {F::Limped, TEXT("limped")},
		{F::Checked, TEXT("checked a body")}, {F::Eased, TEXT("eased")}, {F::Guarded, TEXT("stood over somebody who gave up")}, {F::GaveUp, TEXT("gave up")}, {F::WalkedFire, TEXT("fired on the move")}, {F::WentLow, TEXT("went low")}, {F::HandsUp, TEXT("hands up")}, {F::Cowered, TEXT("cowered")}, {F::DrewSide, TEXT("drew the sidearm")}, {F::LayDown, TEXT("lay down to shoot")}, {F::Slid, TEXT("slid in behind something")}, {F::StruckOut, TEXT("struck out at arm's length")}};
	// What happens to somebody, and what they decide on.
	constexpr int32 Suffered = F::Reeled | F::WentDown | F::GotUp | F::Clutched | F::Limped;
	constexpr int32 TookCover = 100, CameOut = 101, FiredBlind = 102, Reloaded = 103, MovedOn = 104;
}

/** Each act once, however many frames it goes on for. Read from what they did, in a scene where nobody is told to do anything. */
void FSpaceActTake::Count(ASpaceNpc& Who, FWatch& Eye, const double Time)
{
	const auto Note1 = [&](const int32 Act)
	{
		const double* Last = Eye.Did.Find(Act);
		if (!Last || Time-*Last > 2.)
		{
			FTally& Each = Tally.FindOrAdd(Act);
			if (Each.Times++ == 0) { Each.First = Time; }
			Each.Who.Add(Who.Name());
		}
		Eye.Did.Add(Act, Time);
	};
	FSpaceFightActs& Do = Who.Acts();
	for (const auto& Each : ActNames) { if (Do.Seen & Each.Key) { Note1(Each.Key); } }
	Do.Seen = 0; // (only ever read by these takes)
	if (Who.ReloadFor > 0.) { Note1(Reloaded); }
	if (const FSpaceCoverMind* Mind = Who.CoverMind())
	{
		const int32 Now = static_cast<int32>(Mind->Phase);
		if (Now != Eye.Phase && Eye.Phase >= 0) { if (Now == 1) { Note1(MovedOn); } if (Now == 2 && Eye.Phase < 2) { Note1(TookCover); } if (Now == 3) { Note1(CameOut); } if (Now == 4) { Note1(FiredBlind); } }
		Eye.Phase = Now;
	}
}

void FSpaceActTake::Begin(const int32 Id, ASpaceGameMode& Game, ASpaceBattle* Battle, APlanetActor* Planet, ASpaceCharacter& Walker, const int32 Owner,
	const FVector& CentreCm, const FVector& Ahead, const FVector& Up)
{
	Clear();
	for (auto& Each : Others) { if (Each.IsValid()) { Each->Destroy(); } }
	*this = FSpaceActTake();
	SpaceFightWhy::Book().Acts.Reset();
	SpaceFightWhy::Book().bOn = Id == Free || Id == RunDry || Id == Flat || Id == AtArms || Id == Ground || Id == Yields || Id == Over;
	Upright = Up.GetSafeNormal();
	Fore = FVector::VectorPlaneProject(Ahead, Upright).GetSafeNormal();
	Right = Upright^Fore;
	Middle = CentreCm;
	Host = &Game; Fight = Battle; Ball = Planet; OwnerSide = Owner;
	bSides = Id == Free; // (whoever watched it could not tell who was shooting at whom)
	UWorld& World = *Game.GetWorld();
	const int32 Raiders = static_cast<int32>(ESpaceFaction::Kites);
	const double BoothR = -1500.;
	for (int32 Side = 0; Side < 4; ++Side)
	{
		Wall(World, Side == 0 ? 90. : Side == 1 ? -90. : 0., BoothR+(Side < 2 ? 0. : Side == 2 ? 90. : -90.), Side < 2 ? 200. : 12., Side < 2 ? 12. : 200., 260.);
	}
	Walker.PlaceOnFloor(Planet, At(0., BoothR), Fore);
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	const auto We = [&](const uint32 Seed, const double A, const double R) { Ours.Add(Put(Game, Battle, Planet, Owner, Seed, A, R)); };
	const auto They = [&](const uint32 Seed, const double A, const double R) { Theirs.Add(Put(Game, Battle, Planet, Raiders, Seed, A, R)); };
	switch (Id)
	{
	case Struck: case Blown: We(9310, -500., 0.); They(9410, 900., 0.); break;
	case Lamed: Wall(World, -400., -300., 240., 40., 104.); Wall(World, 0., 260., 240., 40., 104.); Wall(World, 900., 0., 260., 40., 104.); We(9313, -900., 0.); They(9411, 1100., 0.); break;
	case Charge: Wall(World, -550., 0., 260., 42., 104.); Wall(World, 650., 0., 260., 40., 104.); We(9316, -750., 30.); They(9412, 850., 0.); break;
	case Fallen:
		Wall(World, -700., -330., 240., 40., 104.); Wall(World, -640., 320., 250., 34., 232.); Wall(World, 850., 0., 300., 40., 104.);
		Wall(World, -430., -190., 240., 40., 104.); // (something to drag them behind)
		We(9319, -850., -300.); We(9320, -260., 60.); We(9323, -850., 330.); They(9413, 1050., 0.);
		break;
	case Yields: Wall(World, -600., 200., 260., 40., 104.); We(9326, -800., 220.); We(9327, -800., -250.); They(9414, 500., 0.); break;
	case Over: Wall(World, -500., 0., 260., 40., 104.); We(9330, -700., 40.); We(9331, -700., -260.); They(9415, 480., 0.); break;
	case Ground:
		Wall(World, -500., 0., 420., 34., 96.); Wall(World, 60., 0., 420., 34., 96.); Wall(World, 1000., 0., 300., 40., 104.);
		We(9334, -760., 20.); They(9416, 1200., 0.);
		break;
	// Round the end of a wall, and there they are.
	case AtArms: Wall(World, 0., -150., 40., 260., 232.); We(9350, -75., 55.); They(9430, 75., 60.); We(9361, -640., 420.); They(9436, 640., -420.); break;
	case Drops:
		Wall(World, -330., 0., 24., 520., 232.); Wall(World, 420., 0., 60., 520., 46.);
		We(9361, 0., -140.); We(9361, 0., 140.); They(9436, 1900., 0.);
		for (int32 I = 0; I < 4; ++I) { We(9600+I*3, 900., -420.+280.*I); }
		break;
	case Shots1: We(9361, -900., 0.); They(9436, 1500., 0.); break;
	case Flat: Wall(World, 1100., 0., 260., 40., 104.); We(9361, -700., 0.); We(9364, -760., 420.); They(9436, 1250., 0.); break;
	case RunDry: Wall(World, -330., 0., 240., 40., 104.); Wall(World, 520., 0., 240., 40., 104.); We(9355, -470., 20.); They(9433, 680., 0.); break;
	case Whole: case Free: case Cost:
		for (const double Sign : {-1., 1.})
		{
			Wall(World, Sign*950., -480., 240., 40., 104.); Wall(World, Sign*930., 60., 230., 30., 232.); Wall(World, Sign*970., 560., 260., 40., 98.);
			Wall(World, Sign*480., 260.*Sign, 230., 42., 106.);
		}
		Wall(World, 0., -260., 260., 60., 112.);
		for (int32 I = 0; I < 3; ++I) { We(9340+I*7, -1150., -400.+400.*I); They(9420+I*5, 1150., -400.+400.*I); }
		if (Id == Free)
		{
			We(9361, -1300., 200.); They(9436, 1300., -200.);
			// (And three who were only passing: whether they run, freeze or cower is theirs to decide.)
			for (int32 I = 0; I < 3 && FSpaceFightActs::More(); ++I)
			{
				ASpaceNpc* Npc = World.SpawnActor<ASpaceNpc>();
				const TCHAR* Looks[] = {TEXT("traveller"), TEXT("worker"), TEXT("trader")};
				Npc->Stand(Looks[I], 9360+I*3, At(-260.+260.*I, 820.+70.*(I%2)), I%2 ? Fore : -Fore, Upright, -1);
				Others.Add(Npc);
			}
		}
		if (Id == Cost) { for (int32 I = 0; I < 5; ++I) { We(9600+I*3, -1320., -520.+260.*I); They(9640+I*3, 1320., -520.+260.*I); } }
		break;
	default:
		Wall(World, -600., -200., 240., 40., 104.); Wall(World, 700., 0., 260., 40., 104.);
		We(9350, -800., -200.); They(9430, 900., 0.);
		for (int32 I = 0; I < 4; ++I)
		{
			ASpaceNpc* Npc = World.SpawnActor<ASpaceNpc>();
			const TCHAR* Looks[] = {TEXT("traveller"), TEXT("worker"), TEXT("trader"), TEXT("traveller")};
			Npc->Stand(Looks[I], 9360+I*3, At(-150.+140.*I, 380.+90.*(I%2)), I%2 ? Fore : -Fore, Upright, -1);
			Others.Add(Npc);
		}
		break;
	}
	Csv = TEXT("frame,time,who,seen,health,phase,out,low,hand,handw,limp_l,limp_r,pain,floored,down,help,after,deep,part,snap,speed,tape,gaveup,mag,crouch,mood\n");
}

void FSpaceActTake::Move(const int32 Id, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Dt, const double Duration)
{
	const FSpaceFightCost::FScope Timed(FSpaceFightCost::Test);
	const auto Live = [](const TArray<TWeakObjectPtr<ASpaceNpc>>& List, const int32 I) { return List.IsValidIndex(I) && List[I].IsValid() ? List[I].Get() : nullptr; };
	ASpaceNpc* One = Live(Ours, 0);
	ASpaceNpc* Foe = Live(Theirs, 0);
	if (!One) { return; }
	// They know of one another from the start.
	// (Not in the free one: there they find one another, or do not. Only when both sides have stood about for a quarter of a minute are they told, once, and that is counted.)
	bool bTell = Id != Free;
	if (Id == Free && Time > 0.)
	{
		bool bAny = false;
		int32 Fit[2] = {0, 0};
		for (int32 Team = 0; Team < 2; ++Team) for (const auto& Each : Team ? Theirs : Ours) { if (Each.IsValid() && !Each->IsOutOfIt() && Each->Acts().GivenUpFor <= 0.) { ++Fit[Team]; bAny |= Each->IsFighting(); } }
		IdleFor = bAny || !Fit[0] || !Fit[1] ? 0. : IdleFor+Dt;
		Fought += bAny ? Dt : 0.;
		if (IdleFor > 15.) { bTell = true; ++Told; IdleFor = 0.; }
	}
	for (int32 Team = 0; Team < 2 && Time > 0. && bTell; ++Team)
	{
		for (const auto& Each : Team ? Theirs : Ours)
		{
			if (!Each.IsValid() || Each->IsOutOfIt() || Each->IsFighting()) { continue; }
			ASpaceNpc* Best = nullptr;
			for (const auto& Other : Team ? Ours : Theirs)
			{
				if (Other.IsValid() && !Other->IsOutOfIt() && (!Best || FVector::Dist(Other->FloorAt, Each->FloorAt) < FVector::Dist(Best->FloorAt, Each->FloorAt))) { Best = Other.Get(); }
			}
			if (!Best) { continue; }
			Each->Foe = Best; Each->Mood = ASpaceNpc::EMood::Fight; Each->MoodFor = 0.; Each->LostFor = 0.; Each->bSeesFoe = true; Each->LastSeenCm = Best->FloorAt;
		}
	}
	const auto Quiet = [](ASpaceNpc* Who) { if (Who) { Who->ShotClock = 1.; Who->BurstLeft = 0; Who->Acts().ThrowNext = 5.; } };
	const auto Whole1 = [](ASpaceNpc* Who) { if (Who && !Who->IsOutOfIt()) { Who->Health = FMath::Max(Who->Health, Who->MaxHealth*.9); } };
	// (The game runs for eleven seconds before anybody looks, and by then they had left the walls the scene is about: back to where it begins.)
	const auto Back = [&](ASpaceNpc* Who, const double A, const double B, const bool bAhead)
	{
		if (!Who || Who->IsOutOfIt()) { return; }
		FVector Floor;
		const FVector To = At(A, B);
		Who->LeaveCover();
		Who->FloorAt = Who->FloorUnder(To, Floor) ? Floor : To;
		Who->Facing = bAhead ? Fore : -Fore;
		if (USpaceAnimInstance* Pose = Who->BodyMesh() ? Cast<USpaceAnimInstance>(Who->BodyMesh()->GetAnimInstance()) : nullptr) { Pose->PutFrame = GFrameCounter; Pose->Cover.Weight = 0.f; }
		UE_LOG(LogTemp, Display, TEXT("[put] frame %llu person %u"), static_cast<uint64>(GFrameCounter), Who->GetUniqueID());
		if (Id == Drops)
		{
			if (Who->Acts().Fell.bLoose) { Who->SettleLoose(); }
			Who->Acts().Fell = {};
			Who->Acts().bRising = Who->Acts().bUpNext = Who->bLaidDown = false;
			if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Who->BodyMesh()->GetAnimInstance())) { Pose->Ride.bOn = false; }
		}
		Who->Acts().bFloored = false;
		if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(Who->CoverMind())) { Mind->To(FSpaceCoverMind::EPhase::Open); Mind->bSpot = false; Mind->Weight = 0.; Mind->PlanIn = .15; Mind->Stress = 0.; Mind->Steps.Drop(); }
	};
	const bool bBegins = !bBegun;
	bBegun = true;
	ASpaceNpc* Star = One;
	switch (Id)
	{
	case Struck:
	{
		// One round after another, each into another part of them, from in front and then from the side.
		Quiet(Foe); Whole1(One); Whole1(Foe);
		// (Where it can be seen: out from behind things, unless they will not come out.)
		// (Stood in the open for all of it: with somewhere to go they were behind it by the second round.)
		FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(One->CoverMind());
		if (Mind && Step1 < 7) { Mind->PlanIn = 3.; Mind->Patience = .2; Mind->Stress = Step1 < 4 ? 0. : .5; }
		const bool bInView = !Mind || !Mind->On() || Mind->Out > .8 || Time > NextAt+3.;
		if (Time > 2. && Time >= NextAt && bInView && Step1 < 7 && One->BodyMesh()->DoesSocketExist(TEXT("spine_04")))
		{
			static const TCHAR* Parts[] = {TEXT("lowerarm_l"), TEXT("upperarm_r"), TEXT("spine_02"), TEXT("spine_04"), TEXT("calf_l"), TEXT("calf_r"), TEXT("head")};
			One->TakeHit(Step1 == 6 ? 9. : 13., One->BodyMesh()->GetSocketLocation(Parts[Step1]), Foe);
			++Step1;
			NextAt = Time+1.9;
		}
		break;
	}
	case Blown:
		Quiet(Foe); Whole1(One); Whole1(Foe);
		if ((Time > 2.5 && Step1 == 0) || (Time > 11. && Step1 == 1))
		{
			One->TakeBlast(34., One->FloorAt+(Step1 == 0 ? Fore*150.+Right*40. : -Fore*120.-Right*90.)+Upright*20., Foe);
			++Step1;
		}
		break;
	case Lamed:
		Whole1(Foe); if (Time < 14.) { Whole1(One); }
		if (Time > 2.5 && Step1 == 0 && One->BodyMesh()->DoesSocketExist(TEXT("calf_r"))) { One->TakeHit(24., One->BodyMesh()->GetSocketLocation(TEXT("calf_r")), Foe); ++Step1; }
		break;
	case AtArms:
		Whole1(One); Whole1(Foe); // (else the first burst ends it)
		for (ASpaceNpc* Each : {Live(Ours, 1), Live(Theirs, 1)}) { if (Each && Each != One && Each != Foe) { Quiet(Each); } } // (a hit from the side takes the blow out of their hands)
		// Face to face, three times. (Put there at the start they were seventeen metres apart by the time anybody looked: the game runs a while before that.)
		if (One && Foe && !One->IsOutOfIt() && !Foe->IsOutOfIt() && Step1 < 3 && Time > .5+4.6*Step1)
		{
			for (int32 I = 0; I < 2; ++I)
			{
				ASpaceNpc* Each = I ? Foe : One;
				ASpaceNpc* Them = I ? One : Foe;
				Back(Each, I ? 58. : -58., 90., I == 0); // (on the open side: at -40 the wall stood between them)
				Each->Foe = Them; Each->Mood = ASpaceNpc::EMood::Fight; Each->MoodFor = 0.; Each->LostFor = 0.; Each->bSeesFoe = true; Each->LastSeenCm = Them->FloorAt;
				Each->Crouch = 0.;
				Each->Acts().StrikeNext = .5*I; // (at .15 both were out of reach before the first of them was allowed to)
				if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(Each->CoverMind())) { Mind->PlanIn = .8; Mind->Nerve = .95; }
			}
			++Step1;
		}
		break;
	case Charge:
		Whole1(One); Whole1(Foe);
		One->Acts().ThrowNext = 5.;
		if (Foe) { Foe->Acts().Charges = 2; if (Time > 3. && !Foe->Acts().Throwing()) { Foe->Acts().ThrowNext = FMath::Min(Foe->Acts().ThrowNext, .4); } }
		if (Foe && Foe->Acts().Throwing()) { Star = Foe; Shown = Foe; NextAt = Time+.35; }
		else if (Shown.IsValid() && Time < NextAt) { Star = Shown.Get(); }
		break;
	case Fallen:
		Whole1(One); Whole1(Live(Ours, 2)); Whole1(Foe);
		if (ASpaceNpc* Mate = Live(Ours, 1); Mate && Step1 == 0)
		{
			// (In the open, some three metres from anything to be dragged behind: they had run into shelter before they were shot, and nobody was dragged anywhere.)
			if (bBegins) { Back(Mate, -190., 90., true); }
			if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(Mate->CoverMind())) { Mind->PlanIn = FMath::Max(Mind->PlanIn, 1.); }
			if (Time > 2.2) { Mate->GoDown(Foe); ++Step1; }
		}
		for (const auto& Each : Ours) { if (Each.IsValid() && Each->Acts().Help != FSpaceFightActs::EHelp::None) { Shown = Each; } }
		if (Shown.IsValid()) { Star = Shown.Get(); }
		break;
	case Yields:
		if (bBegins) { Back(One, -800., 220., true); Back(Live(Ours, 1), -800., -250., true); Back(Foe, 500., 0., false); }
		Whole1(One); Whole1(Live(Ours, 1));
		// (They live long enough to be asked. What they answer is theirs.)
		if (Foe && !Foe->IsOutOfIt() && Time < 10.) { Foe->Health = FMath::Max(Foe->Health, Foe->MaxHealth*.14); }
		if (Foe) { Star = Foe; if (Step1 == 0 && Time > 1.5) { FSpaceCoverMind* Its = const_cast<FSpaceCoverMind*>(Foe->CoverMind()); Its->Nerve = .1; Its->Stress = FMath::Max(Its->Stress, .7); Foe->Acts().bAskedYield = false; // (hard pressed, and not asked before: it may have come up in the eleven seconds nobody saw)
			 Foe->TakeHit(Foe->Health*.72, Foe->ChestPoint(), One); ++Step1; } }
		break;
	case Over:
		Whole1(One); Whole1(Live(Ours, 1));
		if (Foe) { Foe->Acts().bAskedYield = true; } // (this one does not give up: it is about what comes after)
		if (Foe && Time > 3. && Step1 == 0) { Foe->TakeHit(400., Foe->ChestPoint(), One); ++Step1; }
		for (const auto& Each : Ours) { if (Each.IsValid() && Each->Acts().After >= FSpaceFightActs::EAfter::Approach && Each->Acts().Fallen.IsValid()) { Shown = Each; } }
		if (Shown.IsValid()) { Star = Shown.Get(); }
		break;
	case Ground:
		if (bBegins) { Back(One, -760., 20., true); Back(Foe, 1200., 0., false); }
		Whole1(One); Whole1(Foe); Quiet(Foe);
		if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(One->CoverMind())) { Mind->Bold = .95; if (Mind->On() && Mind->PhaseFor > 2.) { Mind->PlanIn = FMath::Min(Mind->PlanIn, .2); Mind->Stress = 0.; } }
		break;
	case RunDry:
		// Few rounds left in the rifle and somebody close by; later on the other one keeps still, and there is time to put the sidearm away.
		Whole1(One); Whole1(Foe);
		One->Acts().bSidearm = true;
		One->Acts().ThrowNext = 5.; if (Foe) { Foe->Acts().ThrowNext = 5.; }
		if (Time > 1.5 && !(One->FightSeen() & FSpaceFightActs::DrewSide)) { One->Mag = FMath::Min(One->Mag, 2); if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(One->CoverMind())) { Mind->Stress = FMath::Max(Mind->Stress, .5); } } // (pressed: with time to spare anyone would change the magazine)
		if (Time > 14.) { Quiet(Foe); }
		break;
	case Flat:
		// Out in the open with somebody a long way off shooting at them.
		Whole1(One); Whole1(Live(Ours, 1)); Whole1(Foe);
		for (const auto* List : {&Ours, &Theirs}) for (const auto& Each : *List) { if (Each.IsValid()) { Each->Acts().ThrowNext = 5.; } }
		for (const auto& Each : Ours) { if (FSpaceCoverMind* Mind = Each.IsValid() ? const_cast<FSpaceCoverMind*>(Each->CoverMind()) : nullptr) { Mind->Patience = .9; Mind->Bold = .2; if (Mind->Phase == FSpaceCoverMind::EPhase::Open && Time < 16.) { Mind->PlanIn = 3.; } } }
		break;
	case Drops:
	{
		// The one on the left as it was filmed, the one on the right by their weight from a quarter of a second on; the same shot, the same way of falling.
		static const double Each = 6.5;
		Quiet(Foe); Whole1(Foe);
		for (const auto& Who : Ours) { Whole1(Who.Get()); if (Who.IsValid()) { Quiet(Who.Get()); if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(Who->CoverMind())) { Mind->PlanIn = 3.; Mind->Patience = .2; Mind->Stress = 0.; } } }
		ASpaceNpc* Two = Live(Ours, 1);
		if (!Foe || !Two) { break; }
		// (from where the shot comes, seen from them; where they stand; at a run)
		struct FCase { double Ahead, Right, At; bool bRuns; };
		static const FCase Cases[] = {{300., 0., 0., false}, {0., 300., 0., false}, {-300., 0., 0., false}, {300., 0., -60., true}, {300., 0., -240., false}, {-300., 0., 330., false}};
		if (Step1 < 12)
		{
			const FCase& Case = Cases[Step1/2];
			const double Then = 1.+Each*(Step1/2);
			if (Step1%2 == 0 && Time > Then) { for (ASpaceNpc* Who : {One, Two}) { Back(Who, Case.At, Who == One ? -140. : 140., true); Who->Crouch = 0.; Who->Acts().Pain = .2; } ++Step1; }
			else if (Step1%2 == 1 && Time > Then+.9)
			{
				One->Acts().bTryLoose = false; Two->Acts().bTryLoose = true;
				One->Acts().TryTake = nullptr;
				for (ASpaceNpc* Who : {One, Two})
				{
					if (Case.bRuns) { Who->MoveDir = Who->Facing; if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(Who->CoverMind())) { Mind->Speed = 420.; } }
					Who->Acts().TryTake = Who == Two ? One->Acts().Fell.Take : nullptr;
					Who->KnockDown(Who->FloorAt+Fore*Case.Ahead+Right*Case.Right+Upright*120., 90.);
				}
				++Step1;
			}
		}
		else if (Step1 < 16 && Time > 1.+Each*6.+5.5*((Step1-12)/2)+(Step1%2 ? .9 : 0.))
		{
			const bool bLoose = Step1 >= 14;
			for (int32 I = 0; I < Ours.Num(); ++I)
			{
				ASpaceNpc* Who = Live(Ours, I);
				if (!Who) { continue; }
				if (Step1%2 == 0) { Back(Who, 0., -500.+200.*I, true); Who->Crouch = 0.; Who->Acts().Pain = .2; }
				else { Who->Acts().bTryLoose = bLoose; Who->Acts().TryTake = nullptr; Who->KnockDown(Who->FloorAt+Fore*300.+Upright*120., 90.); NextAt = Time; }
			}
			++Step1;
		}
		if (Step1 >= 12) { const double Into = Time-NextAt; const int32 Kind = Step1 == 14 && Into < 2. ? 1 : Step1 == 16 && Into < 2. ? 2 : Step1 == 13 || Step1 == 15 ? 0 : -1; if (Kind >= 0) { Dropping[Kind].Add(static_cast<float>(FPlatformTime::ToMilliseconds(GGameThreadTime))); } }
		break;
	}
	case Shots1:
		// Two who stand and shoot at one another, to look at what flies between them.
		Whole1(One); Whole1(Foe);
		for (ASpaceNpc* Each : {One, Foe}) { if (Each) { Each->Acts().ThrowNext = 5.; Each->Mag = Each->GunMag; if (FSpaceCoverMind* Mind = const_cast<FSpaceCoverMind*>(Each->CoverMind())) { Mind->PlanIn = 3.; Mind->Patience = .9; } } }
		break;
	case Free: case Whole: case Cost:
	{
		if (Id == Cost) { for (const auto* List : {&Ours, &Theirs}) for (const auto& Each : *List) { Whole1(Each.Get()); } } // (sixteen to the end)
		// A side with nobody left gets three more from its own end of the pad, but only a while later (twelve seconds; at twenty-two nobody fired for most of half a minute, five times over): being the last one, and having won, are parts of a fight too.
		if (Id == Free && Time > NextIn)
		{
			for (int32 Team = 0; Team < 2; ++Team)
			{
				auto& List = Team ? Theirs : Ours;
				int32 Up1 = 0;
				for (const auto& Each : List) { Up1 += Each.IsValid() && !Each->IsOutOfIt() && Each->Acts().GivenUpFor <= 0. && (Time < 20. || Each->Mood == ASpaceNpc::EMood::Fight || Each->Mood == ASpaceNpc::EMood::Search || Each->Acts().After != FSpaceFightActs::EAfter::None); } // (two had run for it, had calmed down and come strolling back, and for eighty seconds nobody came in their stead)
				Gone[Team] = Up1 > 0 ? -1. : Gone[Team] < 0. ? Time : Gone[Team];
				if (Up1 > 0 || Time-Gone[Team] < 12.) { continue; }
				Gone[Team] = -1.;
				// (The longest dead make room: there are only so many bodies at once.)
				for (int32 I = List.Num()-1; I >= 0; --I) { if (!List[I].IsValid()) { List.RemoveAt(I); } else if (List[I]->IsDead() && List[I]->DeadFor > 20. && List[I] != Shown) { List[I]->Destroy(); List.RemoveAt(I); } }
				for (int32 I = 0; I < 3; ++I) { List.Add(Put(*Host, Fight, Ball, Team ? static_cast<int32>(ESpaceFaction::Kites) : OwnerSide, 9500+7*Sent, Team ? 1450. : -1450., -420.+420.*I)); ++Sent; }
			}
		}
		// Whoever has the most happening to them.
		double Most = -1.;
		for (const auto* List : {&Ours, &Theirs}) for (const auto& Each : *List)
		{
			if (!Each.IsValid() || Each->IsDead()) { continue; }
			const FSpaceFightActs& Do = Each->Acts();
			const double Score = (Do.bFloored ? 5. : 0.)+(Do.Help != FSpaceFightActs::EHelp::None ? 6. : 0.)+(Do.Throwing() ? 4. : 0.)+(Do.RunFor > 0. ? 4. : 0.)+(Do.After >= FSpaceFightActs::EAfter::Approach ? 3. : 0.)+(Do.GivenUpFor > 0. && Do.GivenUpFor < 5. ? 5. : 0.)+(Shown == Each ? 1.5 : 0.)-(Do.GivenUpFor >= 5. && (!Do.WatchedBy.IsValid() || Do.GivenUpFor > 9.) ? 5. : 0.) // (somebody alone on their knees was watched for fifty seconds)
				-(Each->IsOutOfIt() || (Do.bFloored && Do.FlooredFor > 5.) ? 9. : 0.)-(Shown == Each && Time-ShownAt > 12. ? 8. : 0.) // (and somebody lying hurt for thirty)
				+(Each->IsFighting() ? 2. : 0.)+(Each->CoverMind() && Each->CoverMind()->Phase >= FSpaceCoverMind::EPhase::Out ? 1. : 0.);
			if (Score > Most) { Most = Score; Star = Each.Get(); }
		}
		if (Time < NextAt && Shown.IsValid() && !Shown->IsDead()) { Star = Shown.Get(); }
		else if (Star != Shown.Get()) { Shown = Star; ShownAt = Time; NextAt = Time+3.5; }
		break;
	}
	default:
		Whole1(One); Whole1(Foe);
		if (ASpaceNpc* Someone = Live(Others, static_cast<int32>(Time/5.)%4)) { Star = Someone; }
		if (Time > 1.5 && Step1 == 0) { for (const auto& Each : Others) { if (Each.IsValid()) { Each->Warn(One->FloorAt, Foe); } } ++Step1; }
		break;
	}
	// (Nobody watches a body for the rest of a scene.)
	if (Star->IsDead() && Star->DeadFor > 3.5) { for (const auto* List : {&Ours, &Theirs}) for (const auto& Each : *List) { if (Star->IsDead() && Each.IsValid() && !Each->IsDead()) { Star = Each.Get(); } } }
	const FVector Fixed = Middle;
	SpaceReviewCamera::Track(Camera, *Star, [=, this](ACameraActor& Lens, ASpaceNpc& Subject)
	{
		if (Id == Shots1)
		{
			// From the side, from behind the one who shoots, and from beside the one shot at.
			const FVector A = One->FloorAt+Upright*142., B = (Foe ? Foe->FloorAt : A+Fore*2400.)+Upright*142., Line = (B-A).GetSafeNormal(), Side = Upright^Line;
			const int32 Part = FMath::Min(2, static_cast<int32>(Time/(Duration/3.)));
			// (From ahead at a quarter, on whichever side nothing stands between: from the one side there was a wall, and seven seconds of what stood behind them.)
			const auto Quarter = [&](const double S) { return A+Line*540.+Side*(S*320.)+Upright*12.; };
			FCollisionQueryParams Query(FName(TEXT("ActEye")), true);
			Query.AddIgnoredActor(One); if (Foe) { Query.AddIgnoredActor(Foe); }
			FHitResult Hit;
			const bool bShut = Part == 0 && One->GetWorld()->LineTraceSingleByChannel(Hit, Quarter(1.), A, ECC_Visibility, Query);
			const FVector Eye = Part == 0 ? Quarter(bShut ? -1. : 1.) : Part == 1 ? A-Line*190.+Side*52.+Upright*24. : B-Line*260.+Side*62.+Upright*16.;
			const FVector Look = Part == 0 ? A+Line*90. : Part == 1 ? B : A;
			Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Upright).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(62.f);
			return;
		}
		if (Id == Drops)
		{
			// Both in one picture and the camera still, or nobody can say which of them falls like a person.
			const double Along = Time > 1.+6.5*5. && Time < 1.+6.5*6. ? 330. : Time > 1.+6.5*4. && Time < 1.+6.5*5. ? -150. : 0.;
			const bool bAll = Time > 1.+6.5*6.;
			const FVector Look = At(Along, 0.)+Upright*62., Eye = At(Along+(bAll ? 820. : 470.), bAll ? -420. : -330.)+Upright*(bAll ? 230. : 150.);
			Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Upright).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(58.f);
			return;
		}
		if (Id == Whole && Time > Duration*.34 && Time < Duration*.62)
		{
			// As the player would see it, from their own line.
			const FVector Eye = Fixed-Fore*1650.+Right*330.+Upright*172., Look = Fixed+Fore*300.+Upright*90.;
			Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Upright).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(74.f);
			return;
		}
		// Whoever helps and whoever is helped, from the side, by turns with the view there always was: from behind the helper nobody can tell whether they kneel beside or on them.
		if (const ASpaceNpc* Lain = Id == Fallen && Subject.Acts().Help != FSpaceFightActs::EHelp::None && FMath::Fmod(Time, 8.) < 5. ? Subject.Acts().Mate.Get() : nullptr)
		{
			const FVector Between = (Subject.FloorAt+Lain->FloorAt)*.5+Upright*55., Line = FVector::VectorPlaneProject(Lain->FloorAt-Subject.FloorAt, Upright).GetSafeNormal(UE_SMALL_NUMBER, Fore), Side = Upright^Line;
			const double Off = FMath::Clamp(FVector::Dist(Subject.FloorAt, Lain->FloorAt)*1.1+230., 300., 520.);
			FCollisionQueryParams Query(FName(TEXT("ActEye")), true);
			Query.AddIgnoredActor(&Subject); Query.AddIgnoredActor(Lain);
			FHitResult Hit;
			const auto Eye1 = [&](const double S) { return Between+Side*(S*Off)+Upright*75.; };
			const bool bShut = Subject.GetWorld()->SweepSingleByChannel(Hit, Between, Eye1(HelpSide), FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(12.f), Query);
			if (bShut && !Subject.GetWorld()->SweepSingleByChannel(Hit, Between, Eye1(-HelpSide), FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(12.f), Query)) { HelpSide = -HelpSide; }
			Lens.SetActorLocationAndRotation(Eye1(HelpSide), FRotationMatrix::MakeFromXZ(Between-Eye1(HelpSide), Upright).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(56.f);
			return;
		}
		// By turns from ahead of them and over their shoulder at the other side, a while each. What happens to one person is seen from ahead.
		Shot.Toward = FVector::ZeroVector;
		const FSpaceFightActs& Do = Subject.Acts();
		const bool bOwn = Do.bFloored || Do.Help != FSpaceFightActs::EHelp::None || Do.GivenUpFor > 0. || Do.After >= FSpaceFightActs::EAfter::Approach || Subject.IsOutOfIt();
		if (!bOwn && Subject.Foe.IsValid() && FMath::Fmod(Time, 9.) > (Id == Fallen || Id == Yields ? 9. : 4.2)) { Shot.Toward = Subject.Foe->GetActorLocation(); }
		Shot.Upright = Upright; Shot.bByBody = true;
		Shot.Step(Lens, Subject, Dt, 300., 400., Id == Fallen || Id == Blown ? 56.f : 50.f);
		FSpaceFightTake::OverLand(Lens, Upright);
	});
	if (Time <= 0.) { return; }
	++Frames;
	if (Id == Cost)
	{
		// Three seconds with, three without, and the first half second of each is not counted.
		const int32 Now = static_cast<int32>(Time/3.);
		if (Now != Window) { Window = Now; Settled = 0; SpaceFightRate::bOff = (Now & 1) != 0; }
		if (++Settled > 15 && Time > 3.)
		{
			Costs[Now & 1].Add(static_cast<float>(FPlatformTime::ToMilliseconds(GGameThreadTime)));
			if (!(Now & 1)) { Draws.Add(static_cast<float>(FPlatformTime::ToMilliseconds(GRenderThreadTime))); Cards.Add(static_cast<float>(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()))); }
		}
		Bodies = Close = 0;
		for (const auto* List : {&Ours, &Theirs}) for (const auto& Each : *List)
		{
			if (!Each.IsValid() || Each->IsOutOfIt() || !Each->IsMetaHumanBody() || !Each->BodyMesh()) { continue; }
			++Bodies;
			Close += !Each->BodyMesh()->bEnableUpdateRateOptimizations;
		}
	}
	// Half a metre between any two, except where one has hold of the other.
	{
		TArray<const ASpaceNpc*, TInlineAllocator<24>> Up1;
		for (const auto* List : {&Ours, &Theirs, &Others}) for (const auto& Each : *List)
		{
			if (Each.IsValid() && !Each->IsDead() && !Each->IsDown() && !Each->IsAway() && !Each->Acts().bFloored && Each->Acts().Help == FSpaceFightActs::EHelp::None) { Up1.Add(Each.Get()); }
		}
		bool bAny = false;
		for (int32 I = 0; I < Up1.Num(); ++I) for (int32 J = I+1; J < Up1.Num(); ++J)
		{
			const double Far = FVector::Dist(Up1[I]->FloorAt, Up1[J]->FloorAt);
			// (From middle to middle; a body is some 45 cm through.)
			if (Far < Nearest) { Nearest = Far; NearestTo = FString::Printf(TEXT("%s and %s at %.2f s"), *Up1[I]->Name(), *Up1[J]->Name(), Time); }
			// (Two who run away side by side may do so a little closer than two who stand.)
			bAny |= Far < (Up1[I]->Coast.Told.Size() > 200. && Up1[J]->Coast.Told.Size() > 200. ? 70. : 95.);
		}
		Pressed1 += bAny;
	}
	for (const auto* List : {&Ours, &Theirs, &Others}) for (const auto& Each : *List)
	{
		ASpaceNpc* Who = Each.Get();
		if (!Who || Who->IsAway()) { continue; }
		Union |= Who->FightSeen();
		if (Who->Acts().GivenUpFor > 1.)
		{
			// Nothing in the hands of somebody who gave up, whoever put it there.
			TInlineComponentArray<UStaticMeshComponent*> Things;
			Who->GetComponents(Things);
			for (const UStaticMeshComponent* Thing : Things)
			{
				if (!Thing->IsVisible() || !Thing->GetStaticMesh() || Thing->bHiddenInGame) { continue; }
				const FString Socket = Thing->GetAttachSocketName().ToString();
				if (!Socket.Contains(TEXT("hand")) && !Socket.Contains(TEXT("grip")) && !Thing->GetStaticMesh()->GetName().Contains(TEXT("rifle")) && !Thing->GetStaticMesh()->GetName().Contains(TEXT("pistol"))) { continue; }
				++FullHands;
				FullOf = FString::Printf(TEXT("%s at %s of %s"), *Thing->GetStaticMesh()->GetName(), *Socket, *Who->Name());
			}
		}
		const USkeletalMeshComponent* Body = Who->BodyMesh();
		if (!Who->IsMetaHumanBody() || !Body || !Body->DoesSocketExist(TEXT("spine_04")) || Who->IsDead()) { Watches.Remove(Each); continue; }
		FWatch& Eye = Watches.FindOrAdd(Each);
		++Eye.Frames;
		// (Going over from being laid out to standing the place moves at once and the bones read here are still the last frame's: 30 cm in the ground, and nothing of it to be seen.)
		const USpaceAnimInstance* Posed = Cast<USpaceAnimInstance>(Body->GetAnimInstance());
		const bool bLays = Posed && Posed->Ride.bOn, bGoesOver = bLays != Eye.bLay;
		Eye.bLay = bLays;
		if (bGoesOver || (Posed && Posed->PutFrame > 0 && GFrameCounter-Posed->PutFrame < 4)) { Eye.Frames = 4; continue; } // (nor where the scene has set them down)
		const FVector Head = Body->GetSocketLocation(TEXT("head"));
		// (Further off they are posed every few frames only: all of a step in one, and nobody sees it from there.)
		Eye.Near = FVector::Dist(Camera.GetActorLocation(), Head) > 1200. ? 0 : Eye.Near+1;
		if (Id == Free) { Count(*Who, Eye, Time); }
		const double Snap = Eye.Frames > 6 ? (Eye.Head[0]-(Eye.Head[1]+Head)*.5).Size() : 0.;
		Eye.Head[1] = Eye.Head[0];
		Eye.Head[0] = Head;
		if (Eye.Near > 6)
		{
			if (Snap > Jump) { Jump = Snap; JumpAt = Time; JumpBy = Who->Name(); }
			Jumps += Snap > 7.;
		}
		else { FarJump = FMath::Max(FarJump, Snap); FarJumps += Snap > 7.; }
		// Nobody is in the ground, however they come to be on it.
		double Deep = 0.;
		const TCHAR* Part = TEXT("-");
		struct FBit { const TCHAR* Name; double Thick; };
		static const FBit Bits[] = {{TEXT("head"), 7.}, {TEXT("spine_04"), 9.}, {TEXT("pelvis"), 9.}, {TEXT("hand_l"), 1.5}, {TEXT("hand_r"), 1.5}, {TEXT("lowerarm_l"), 3.5}, {TEXT("lowerarm_r"), 3.5}, {TEXT("calf_l"), 4.5}, {TEXT("calf_r"), 4.5}, {TEXT("ball_l"), 1.}, {TEXT("ball_r"), 1.}};
		for (const FBit& Bit : Bits)
		{
			const FVector There = Body->GetSocketLocation(FName(Bit.Name));
			double Under = Bit.Thick-((There-Who->FloorAt) | Upright);
			// (Lying down a slope, the feet are lower than the hips, and not in it.)
			// (The first thing under it from knee height, whatever it is. Asked for a floor to stand on from higher up, it named another one.)
			if (Under > 4.)
			{
				const FVector Level = There+Upright*((Who->FloorAt-There) | Upright);
				FCollisionQueryParams Query(FName(TEXT("ActFloor")), true, Who);
				for (const auto* Them : {&Ours, &Theirs, &Others}) for (const auto& One1 : *Them) { if (One1.IsValid()) { Query.AddIgnoredActor(One1.Get()); } }
				FHitResult Hit;
				if (Who->GetWorld()->LineTraceSingleByChannel(Hit, Level+Upright*24., Level-Upright*60., ECC_Visibility, Query) && !Hit.bStartPenetrating && (Hit.ImpactNormal | Upright) > .7) { Under = Bit.Thick-((There-Hit.ImpactPoint) | Upright); }
			}
			// (A toe a little way down is hidden by the sole, the grass and the dust: what anybody would see is a boot half gone.)
			if (Bit.Name[0] == TEXT('b')) { Under = FMath::Max(0., Under-3.); }
			if (Under > Deep) { Deep = Under; Part = Bit.Name; }
		}
		if (Deep > 60. && !Who->IsDead())
		{
			// (Seen twice, for one frame each: somebody standing whose whole body lay two metres down. Who moved it, the figure or its bones?)
			UE_LOG(LogTemp, Display, TEXT("[act] %s lies %.0f cm down, frame %llu: figure %s, body %s turned %s, hips %s, head %s, floor %s, detail %d, of %d bones"), *Who->Name(), Deep, GFrameCounter, *Who->GetActorLocation().ToCompactString(),
				*Body->GetComponentLocation().ToCompactString(), *Body->GetComponentRotation().ToCompactString(), *Body->GetSocketLocation(TEXT("pelvis")).ToCompactString(), *Body->GetSocketLocation(TEXT("head")).ToCompactString(),
				*Who->FloorAt.ToCompactString(), Body->GetPredictedLODLevel(), Body->GetComponentSpaceTransforms().Num());
		}
		if (Deep > Deepest) { Deepest = Deep; DeepAt = Time; DeepIn = FString::Printf(TEXT("%s of %s"), Part, *Who->Name()); }
		const FSpaceFightActs& Do = Who->Acts();
		const FSpaceCoverMind* Mind = Who->CoverMind();
		if (Frames%(Id == Free ? 10 : 2) == 0 || Snap > 7.)
		{
			Csv += FString::Printf(TEXT("%d,%.2f,%s%s,%d,%.0f,%d,%.2f,%.2f,%d,%.2f,%.2f,%.2f,%.2f,%d,%d,%d,%d,%.1f,%s,%.1f,%.0f,%u,%d,%d,%.2f,%d\n"), Frames, Time, *Who->Name().Replace(TEXT(","), TEXT(" ")), Who == Star ? TEXT("*") : TEXT(""), Do.Seen, Who->Health,
				Mind ? static_cast<int32>(Mind->Phase) : -1, Mind ? Mind->Out : 0., Do.Body.Low, static_cast<int32>(Do.Body.Hand), Do.Body.HandWeight, Do.Leg[0], Do.Leg[1], Do.Pain, Do.bFloored+2*Do.bRising, Who->IsDown(),
				static_cast<int32>(Do.Help), static_cast<int32>(Do.After), Deep, Part, Snap, Who->StreetVelocityCm(), Who->GetUniqueID(), Who->HasGivenUp(), Who->Mag, Who->Crouch, static_cast<int32>(Who->Mood));
		}
	}
	{
		using F = FSpaceFightActs;
		// What each is about, and how long into it that is best seen.
		const TPair<int32, double> About = Id == Blown ? TPair<int32, double>{F::WentDown, .45} : Id == Lamed ? TPair<int32, double>{F::Limped, .6} : Id == Charge ? TPair<int32, double>{F::Threw, .1}
			: Id == Fallen ? TPair<int32, double>{F::Tended, 1.5} : Id == Yields ? TPair<int32, double>{F::GaveUp, 2.2} : Id == Over ? TPair<int32, double>{F::Checked, .8} : Id == Ground ? TPair<int32, double>{F::Vaulted, .42}
			: Id == Bystanders ? TPair<int32, double>{F::Cowered | F::HandsUp, 1.2} : Id == RunDry ? TPair<int32, double>{F::DrewSide, 1.3} : Id == Flat ? TPair<int32, double>{F::LayDown, 2.4} : Id == AtArms ? TPair<int32, double>{F::StruckOut, .3} : TPair<int32, double>{F::Threw | F::Tended | F::WentDown, .5};
		const bool bNow = Id == Struck ? Step1 >= 3 : (Star->FightSeen() & About.Key) != 0;
		if (HeroAt < 0. && (bNow || Time > Duration*.7)) { HeroAt = Time+(Id == Struck ? .12 : About.Value); }
		if (!bHero && HeroAt >= 0. && Time >= HeroAt && !HeroFile.IsEmpty() && !FScreenshotRequest::IsScreenshotRequested())
		{
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FScreenshotRequest::RequestScreenshot(ShotDir/HeroFile, false, false);
			bHero = true;
		}
	}
	if (Stills < 10 && Time >= (Stills+.6)*Duration/10. && !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("act_%d_%d.png"), Id, Stills++), false, false);
	}
}

bool FSpaceActTake::End(const int32 Id, const FString& ShotDir, FString& Note)
{
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Csv, *(ShotDir/FString::Printf(TEXT("act_%d.csv"), Id)), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	using F = FSpaceFightActs;
	FString Did;
	int32 Count = 0;
	for (const auto& Each : ActNames) { if (Union & Each.Key) { Did += (Did.IsEmpty() ? TEXT("") : TEXT(", ")); Did += Each.Value; ++Count; } }
	bool bDid = true;
	switch (Id)
	{
	case Blown: case Drops: bDid = (Union & F::WentDown) && (Union & F::GotUp); break;
	case Lamed: bDid = (Union & F::Limped) != 0; break;
	case Charge: bDid = (Union & F::Threw) && (Union & (F::RanFrom | F::Ducked)); break;
	case Fallen: bDid = (Union & F::Tended) != 0; break;
	case Yields: bDid = (Union & F::GaveUp) != 0; break;
	case Over: bDid = (Union & F::Checked) && (Union & F::Eased); break;
	case Ground: bDid = (Union & (F::Vaulted | F::WalkedFire)) != 0; break;
	case Whole: bDid = Count >= 4; break;
	case Shots1: bDid = true; break;
	case Cost: bDid = Costs[0].Num() > 60 && Costs[1].Num() > 60; break;
	case Free:
	{
		int32 Chosen = 0;
		for (const auto& Each : ActNames) { Chosen += !(Each.Key & Suffered) && Tally.Contains(Each.Key); }
		bDid = Chosen >= 5;
		break;
	}
	case Flat: bDid = (Union & F::LayDown) != 0; break;
	case AtArms: bDid = (Union & F::StruckOut) != 0; break;
	case RunDry: bDid = (Union & F::DrewSide) != 0; break;
	default: break;
	}
	Note += FString::Printf(TEXT(" seen: %s; deepest in the ground %.1f cm (%s at %.2f s); head thrown in one frame peak %.1f cm (%s at %.2f s), %d times; charges gone off %d; %d frames"), Did.IsEmpty() ? TEXT("nothing") : *Did,
		Deepest, *DeepIn, DeepAt, Jump, *JumpBy, JumpAt, Jumps, SpaceFightCharge::GoneOff(), Frames);
	Note += FString::Printf(TEXT("; further than 12 m from the camera %d jumps, peak %.1f cm (not counted)"), FarJumps, FarJump);
	Note += FString::Printf(TEXT("; in the hands of those who gave up: %d frames (%s); nearest two people %.0f cm (%s), %d frames under 95"), FullHands, *FullOf, Nearest, *NearestTo, Pressed1);
	SpaceFightRate::bOff = false;
	if (Id == Cost && Costs[0].Num() && Costs[1].Num())
	{
		const auto Of = [](TArray<float>& List, const double At) { List.Sort(); return List[FMath::Clamp(static_cast<int32>(At*List.Num()), 0, List.Num()-1)]; };
		const float Mid[2] = {Of(Costs[0], .5), Of(Costs[1], .5)}, High[2] = {Of(Costs[0], .95), Of(Costs[1], .95)};
		UE_LOG(LogTemp, Display, TEXT("[cost] %d people fighting: game thread median %.2f ms posed every frame, %.2f ms as before (%.2f more); 95%% %.2f and %.2f; %d and %d frames"), Bodies, Mid[0], Mid[1], Mid[0]-Mid[1], High[0], High[1], Costs[0].Num(), Costs[1].Num());
		UE_LOG(LogTemp, Display, TEXT("[cost threads] ms, median / 95%% / worst: game %.2f / %.2f / %.2f, render %.2f / %.2f / %.2f, card %.2f / %.2f / %.2f; %d frames"), Mid[0], High[0], Of(Costs[0], 1.), Of(Draws, .5), Of(Draws, .95), Of(Draws, 1.), Of(Cards, .5), Of(Cards, .95), Of(Cards, 1.), Draws.Num());
	}
	if (Id == Drops)
	{
		const auto Of = [](TArray<float>& List, const double At) { List.Sort(); return List.Num() ? List[FMath::Clamp(static_cast<int32>(At*List.Num()), 0, List.Num()-1)] : 0.f; };
		UE_LOG(LogTemp, Display, TEXT("[falls cost] game thread, median / 95%%, ms: six standing %.2f / %.2f, six falling by clip %.2f / %.2f, by weight %.2f / %.2f; %d, %d, %d frames"), Of(Dropping[0], .5), Of(Dropping[0], .95), Of(Dropping[1], .5), Of(Dropping[1], .95),
			Of(Dropping[2], .5), Of(Dropping[2], .95), Dropping[0].Num(), Dropping[1].Num(), Dropping[2].Num());
	}
	const bool bPassed = bDid && Deepest < 12. && Jumps == 0 && FullHands < 3 && Pressed1 < 10;
	if (Id == Free)
	{
		const auto Tell = [&](const int32 Act, const TCHAR* Words, const TCHAR* Kind)
		{
			const FTally* Each = Tally.Find(Act);
			UE_LOG(LogTemp, Display, TEXT("[free] %s: %s, %d times by %d people, first at %.1f s"), Kind, Words, Each ? Each->Times : 0, Each ? Each->Who.Num() : 0, Each ? Each->First : -1.);
		};
		UE_LOG(LogTemp, Display, TEXT("[free] fighting %.0f s; had to be told of one another %d times; %d more people sent in"), Fought, Told, Sent);
		Tell(TookCover, TEXT("went behind something"), TEXT("chosen")); Tell(MovedOn, TEXT("set off for another place"), TEXT("chosen")); Tell(CameOut, TEXT("came out to fire"), TEXT("chosen"));
		Tell(FiredBlind, TEXT("fired blind"), TEXT("chosen")); Tell(Reloaded, TEXT("reloaded"), TEXT("chosen"));
		for (const auto& Each : ActNames) { Tell(Each.Key, Each.Value, Each.Key & Suffered ? TEXT("happened to them") : TEXT("chosen")); }
		for (auto& Act : SpaceFightWhy::Book().Acts)
		{
			Act.Value.ValueSort([](const SpaceFightWhy::FNo& A, const SpaceFightWhy::FNo& B) { return A.Times > B.Times; });
			for (const auto& Each : Act.Value) { UE_LOG(LogTemp, Display, TEXT("[why] %s: %s, %d times, least %.2f mean %.2f most %.2f"), *Act.Key, *Each.Key, Each.Value.Times, Each.Value.Least, Each.Value.Sum/Each.Value.Times, Each.Value.Most); }
		}
		SpaceFightWhy::Book().bOn = false;
	}
	else if (SpaceFightWhy::Book().bOn) // (the staged ones say it too)
	{
		for (const auto& Act : SpaceFightWhy::Book().Acts) { for (const auto& Each : Act.Value) { UE_LOG(LogTemp, Display, TEXT("[why] #%d %s: %s, %d times, mean %.2f"), Id, *Act.Key, *Each.Key, Each.Value.Times, Each.Value.Sum/FMath::Max(1, Each.Value.Times)); } }
		SpaceFightWhy::Book().bOn = false;
	}
	UE_LOG(LogTemp, Display, TEXT("[act] #%d passed=%d%s"), Id, bPassed, *Note);
	for (auto& Each : Others) { if (Each.IsValid()) { Each->Destroy(); } }
	Others.Reset();
	Clear();
	return bPassed;
}
