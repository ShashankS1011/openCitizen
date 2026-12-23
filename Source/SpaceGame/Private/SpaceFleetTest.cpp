// A fleet battle, run by `python3 Tools/ue.py fleet`: the player, fleet captain of a Combine fleet (three task groups,
// a carrier with two squadrons), against a Guild fleet (a cruiser's group and a carrier's, two squadrons), out over
// Fallow. The carriers launch; the battle map is opened and pictured; the player's orders reach the groups and are
// carried out (a group sent ahead closes, one told to hold stays, formations are kept, a squadron sent to strike goes);
// an enemy ship knocked out is boarded and taken or the boarders thrown back; and the battle is fought to its end.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceWarship.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceFleet, Display, All);

void ASpaceGameMode::TickFleetTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("fleet"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const double Now = GetWorld()->GetTimeSeconds();
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceFleet, Display, TEXT("[fleet] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		TestLogAt = 0.0;
	};
	const auto Picture = [this](const TCHAR* Name, const bool bHud)
	{
		const FString File = ShotDir / FString::Printf(TEXT("fleet_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false); // (the HUD and the battle map are drawn into the picture either way)
		(void)bHud;
	};
	FSpaceFleetBattle* War = FleetWar.Get();
	// Group ids, as set out.
	static int32 Hammer = -1, Anvil = -1, Lantern = -1, Red = -1, Blue = -1, Iron = -1, Keep = -1, Hawk = -1, Gull = -1;
	const auto Spread = [War](const int32 Id)
	{
		// How far, on average, its ships are from their places in the formation (metres).
		const FFleetGroup* Of = War ? War->Group(Id) : nullptr;
		double Sum = 0.0;
		int32 Count = 0;
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Of ? Of->Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
		{
			if (Each.IsValid() && Each->IsAlive())
			{
				Sum += FVector::Dist(Each->GetActorLocation(), Each->Command.StationCm) / 100.0;
				++Count;
			}
		}
		return Count > 0 ? Sum / Count : 0.0;
	};

	if (TestPhase == 0)
	{
		// Out over Fallow, eighty kilometres up, the pilot in her seat; the battle set out about her.
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(FSpaceSystem::Outpost, Up);
		const FVector UpCm = PlanetUnreal::Direction(Up);
		const FVector Ahead = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector Here = PlanetUnreal::Position(SkyM);
		Ship->SeatPilot(Walker);
		Ship->PlaceInFlight(Planet, Here, Ahead, UpCm);
		FSpaceFleetBattle& Set = StartFleetBattle(Here + Ahead * 1500000.0, UpCm);
		const FVector Right = FVector::CrossProduct(UpCm, Ahead);
		const int32 Ours = Set.AddSide(ESpaceFaction::Combine, TEXT("Combine"), true);
		const int32 Theirs = Set.AddSide(ESpaceFaction::Guild, TEXT("Guild"), false);
		Hammer = Set.AddTaskGroup(Ours, TEXT("Hammer"), {ESpaceWarshipClass::Corvette, ESpaceWarshipClass::Corvette}, Here + Ahead * 200000.0, Ahead);
		Anvil = Set.AddTaskGroup(Ours, TEXT("Anvil"), {ESpaceWarshipClass::Frigate, ESpaceWarshipClass::Destroyer}, Here + Ahead * 300000.0 + Right * 600000.0, Ahead);
		Lantern = Set.AddTaskGroup(Ours, TEXT("Lantern"), {ESpaceWarshipClass::Carrier, ESpaceWarshipClass::Corvette}, Here - Ahead * 500000.0 - Right * 300000.0, Ahead);
		Red = Set.AddSquadron(Ours, TEXT("Red"), Lantern, 5);
		Blue = Set.AddSquadron(Ours, TEXT("Blue"), Lantern, 5);
		const FVector There = Here + Ahead * 3800000.0;
		Iron = Set.AddTaskGroup(Theirs, TEXT("Iron"), {ESpaceWarshipClass::Cruiser, ESpaceWarshipClass::Corvette, ESpaceWarshipClass::Corvette}, There, -Ahead);
		Keep = Set.AddTaskGroup(Theirs, TEXT("Keep"), {ESpaceWarshipClass::Carrier, ESpaceWarshipClass::Destroyer}, There + Ahead * 600000.0 + Right * 400000.0, -Ahead);
		Hawk = Set.AddSquadron(Theirs, TEXT("Hawk"), Keep, 5);
		Gull = Set.AddSquadron(Theirs, TEXT("Gull"), Keep, 4);
		Set.SetPlayer(Ours, EFleetPost::FleetCaptain, Hammer);
		// (Faster than life, to fight it out in a few minutes.)
		GetWorld()->GetWorldSettings()->SetTimeDilation(2.0f);
		int32 Ships = 0;
		for (const FFleetGroup& Each : Set.Groups)
		{
			Ships += Each.bSquadron ? 0 : Set.Alive(Each);
		}
		Check(Ships == 11, FString::Printf(TEXT("two fleets set out, 38 km apart: %d warships (the Combine's 6 and the player's ship, the Guild's 5)"), Ships));
		Next();
	}
	else if (TestPhase == 1)
	{
		// The carriers launch.
		const int32 Up = War ? War->Alive(*War->Group(Red)) + War->Alive(*War->Group(Blue)) + War->Alive(*War->Group(Hawk)) + War->Alive(*War->Group(Gull)) : 0;
		if (Up >= 12 || T > 40.0)
		{
			Check(Up >= 12, FString::Printf(TEXT("the carriers launch: %d fighters out in %.0f s"), Up, T));
			// The battle map, as the fleet captain sees it.
			Ship->bTacticalMap = true;
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		if (T > 2.0 && TestNote == 0)
		{
			TestNote = 1;
			FleetSelected = Anvil;
			Picture(TEXT("1_map"), true);
		}
		if (T > 3.5)
		{
			Ship->bTacticalMap = false;
			// Orders: Anvil ahead on Iron, aggressive, in line; Lantern to hold; Red to strike the Guild's carrier group.
			FFleetOrders Ahead = War->Group(Anvil)->Ordered;
			Ahead.Move = EFleetMove::Advance;
			Ahead.Stance = ASpaceRaider::EStance::Aggressive;
			Ahead.Formation = EFleetFormation::Line;
			Ahead.TargetGroup = Iron;
			FFleetOrders Hold = War->Group(Lantern)->Ordered;
			Hold.Move = EFleetMove::Hold;
			FFleetOrders Strike = War->Group(Red)->Ordered;
			Strike.Strike = EFleetStrike::Strike;
			Strike.TargetGroup = Keep;
			Strike.Stance = ASpaceRaider::EStance::Aggressive;
			const bool bGiven = War->Give(Anvil, Ahead, Now).IsEmpty() && War->Give(Lantern, Hold, Now).IsEmpty() && War->Give(Red, Strike, Now).IsEmpty();
			TestCredits = FMath::RoundToInt32(FVector::Dist(War->Group(Anvil)->Anchor, War->CentreOf(1)) / 100.0);
			TestLow = FVector::Dist(War->Group(Lantern)->Anchor, War->CentreOf(0)) / 100.0;
			TestHigh = 0.0;
			const FVector Kept = War->Group(Lantern)->Anchor;
			TestAt = Kept;
			Check(bGiven, TEXT("the fleet captain's orders are given: Anvil ahead on Iron, Lantern to hold, Red to strike the Guild carrier"));
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		const FFleetGroup* A = War->Group(Anvil);
		const FFleetGroup* L = War->Group(Lantern);
		// (An order takes up to two seconds to reach a green leader: looked at after three.)
		if (T > 3.0 && TestNote == 0)
		{
			TestNote = 1;
			Check(A->Acting == A->Ordered, FString::Printf(TEXT("the orders have reached Anvil (%s)"), *War->Describe(A->Acting, false)));
		}
		if (T > 40.0 && TestNote == 1)
		{
			TestNote = 2;
			const double Then = TestCredits;
			const double Gap = FVector::Dist(A->Anchor, War->CentreOf(1)) / 100.0;
			Check(Gap < Then - 2000.0, FString::Printf(TEXT("Anvil has closed on the enemy: %.1f km off, from %.1f"), Gap / 1000.0, Then / 1000.0));
			Check(FVector::Dist(L->Anchor, TestAt) < 50000.0, FString::Printf(TEXT("Lantern has held: %.0f m from where it was told to"), FVector::Dist(L->Anchor, TestAt) / 100.0));
			Check(Spread(Anvil) < 2500.0, FString::Printf(TEXT("Anvil keeps its line: its ships %.0f m from their places on average"), Spread(Anvil)));
			const FFleetGroup* R = War->Group(Red);
			Check(R->Acting.Strike == EFleetStrike::Strike && R->Target.IsValid(), FString::Printf(TEXT("Red is on its strike: %s"), *R->Doing));
		}
		// A picture of it: from behind Anvil, toward the enemy. The camera goes along with her for three seconds first: taken at the
		// jump it still had the cockpit's exposure, and every hull in the sun was white.
		if (TestNote == 2 && T < 47.0)
		{
			const ASpaceRaider* Lead = A->Members.Num() > 0 ? A->Members[0].Get() : nullptr;
			if (Lead)
			{
				const FVector Toward = (War->CentreOf(1) - Lead->GetActorLocation()).GetSafeNormal();
				const FVector Across = FVector::CrossProduct(War->Up, Toward);
				const FVector From = Lead->GetActorLocation() - Toward * 22000.0 + Across * 9000.0 + War->Up * 5000.0;
				Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Lead->GetActorLocation() + Toward * 30000.0 - From, War->Up).Rotator());
				Camera->GetCameraComponent()->SetFieldOfView(50.f);
				GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
				static bool bLinePictured = false;
				if (T > 46.2 && !bLinePictured) { bLinePictured = true; Picture(TEXT("2_line"), false); }
			}
		}
		if (T > 47.5 && TestNote == 2)
		{
			// And the command view, close on Anvil's line.
			TestNote = 3;
			GetWorld()->GetFirstPlayerController()->SetViewTarget(Ship);
			FleetSelected = Anvil;
			Ship->bTacticalMap = true;
		}
		if (T > 49.0 && TestNote == 3 && CommandView.bOpen)
		{
			TestNote = 4;
			CommandView.Focus = A->Anchor;
			CommandView.Distance = 350000.0;
			CommandView.Pitch = 0.55;
		}
		if (T > 50.5 && TestNote == 4)
		{
			TestNote = 5;
			Picture(TEXT("2b_command_close"), true);
		}
		if (T > 52.0 && TestNote == 5)
		{
			Ship->bTacticalMap = false;
			Next();
		}
	}
	else if (TestPhase == 4)
	{
		// A boarding: the nearest enemy warship knocked out (her engines shot away), and Anvil told to board her.
		if (TestNote == 0)
		{
			// (The enemy warship nearest to one of the player's that has boarders to send: no carrier.)
			ASpaceWarship* Prize = nullptr;
			int32 PrizeGroup = -1;
			int32 Boarder = -1;
			double Nearest = 1.0e18;
			for (const FFleetGroup& Theirs : War->Groups)
			{
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Theirs.Members)
				{
					ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
					if (Theirs.Side != 1 || !Big || !Big->IsAlive() || Big->Kind().Hangar > 0)
					{
						continue;
					}
					for (const FFleetGroup& Ours : War->Groups)
					{
						for (const TWeakObjectPtr<ASpaceRaider>& Mine : Ours.Members)
						{
							const ASpaceWarship* From = Cast<ASpaceWarship>(Mine.Get());
							const double Far = From ? FVector::Dist(From->GetActorLocation(), Big->GetActorLocation()) : 1.0e18;
							if (Ours.Side == 0 && From && From->IsAlive() && From->SecurityLeft() >= 3 && Far < Nearest)
							{
								Nearest = Far;
								Prize = Big;
								PrizeGroup = Theirs.Id;
								Boarder = Ours.Id;
							}
						}
					}
				}
			}
			if (!Prize || Boarder < 0)
			{
				Check(false, TEXT("an enemy warship to board, and boarders to send"));
				Next();
				return;
			}
			// (As if her stern had taken the main guns of the line.)
			for (int32 Hit = 0; Hit < 400 && !Prize->IsDisabled(); ++Hit)
			{
				Prize->TakeHit(60.0, Prize->GetActorLocation() - Prize->GetActorForwardVector() * Prize->LengthM() * 45.0, nullptr);
			}
			// (Staged: one of the boarding group's ships has come alongside her, three kilometres off.)
			for (const TWeakObjectPtr<ASpaceRaider>& Mine : War->Group(Boarder)->Members)
			{
				if (ASpaceWarship* From = Cast<ASpaceWarship>(Mine.Get()); From && From->IsAlive() && From->SecurityLeft() >= 3)
				{
					From->SetActorLocation(Prize->GetActorLocation() + FVector::CrossProduct(War->Up, Prize->GetActorForwardVector()) * 300000.0);
					Nearest = 300000.0;
					break;
				}
			}
			FFleetOrders Board = War->Group(Boarder)->Ordered;
			Board.Move = EFleetMove::ToPoint;
			Board.Point = Prize->GetActorLocation();
			Board.TargetGroup = PrizeGroup;
			Board.BoardGroup = PrizeGroup;
			Board.Stance = ASpaceRaider::EStance::Neutral;
			War->Give(Boarder, Board, Now);
			Check(Prize->IsDisabled(), FString::Printf(TEXT("%s is knocked out (engines %.0f%%, hull %.0f%%): %s is sent to board her, %.1f km off"), *Prize->Title(),
				Prize->Part(ASpaceWarship::EPart::Engines) * 100.0, Prize->HullShare() * 100.0, *War->Group(Boarder)->Name, Nearest / 100000.0));
			TestNote = 1;
			TestNumber = War->Captured;
		}
		bool bAboard = false;
		for (const FFleetGroup& Each : War->Groups)
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
				bAboard |= Big && Big->IsBeingBoarded();
			}
		}
		if (bAboard && TestNote == 1)
		{
			TestNote = 2;
			Check(true, FString::Printf(TEXT("%.0f s on: the boarders are across"), T));
			Ship->bTacticalMap = true;
		}
		if (TestNote == 2 && T > TestLogAt + 1.0 && Ship->bTacticalMap && TestLogAt == 0.0)
		{
			TestLogAt = T;
			Picture(TEXT("3_boarding"), true);
		}
		if (TestNote == 2 && TestLogAt > 0.0 && T > TestLogAt + 1.5)
		{
			Ship->bTacticalMap = false;
		}
		const bool bSettled = TestNote == 2 && !bAboard;
		if (bSettled || T > 240.0)
		{
			Check(bSettled, bSettled ? (War->Captured > TestNumber ? FString::Printf(TEXT("the boarding is over in %.0f s: she is taken, and fights for the Combine"), T)
				: FString::Printf(TEXT("the boarding is over in %.0f s: the boarders were thrown back"), T)) : TEXT("the boarding is settled"));
			// The rest of it left to the fleet captain's officers (each group as its leader sees fit).
			for (const FFleetGroup& Each : War->Groups)
			{
				if (Each.Side == 0 && !Each.bPlayers)
				{
					War->Delegate(Each.Id, true);
				}
			}
			Next();
		}
	}
	else if (TestPhase == 5)
	{
		// Nerve: an enemy group already wavering loses a ship and breaks (out of it, falling back, whatever it was told);
		// rallied, it takes its orders again.
		static int32 Shaken = -1;
		if (TestNote == 0)
		{
			Shaken = -1;
			for (int32 Pass = 0; Pass < 2 && Shaken < 0; ++Pass)
			{
				for (const FFleetGroup& Each : War->Groups)
				{
					if (Each.Side == 1 && !Each.bSquadron && !Each.bBroken && War->Present(Each) >= 2 && (Pass == 1 || Each.Id != War->Sides[1].Flagship))
					{
						Shaken = Each.Id;
						break;
					}
				}
			}
			if (Shaken < 0)
			{
				Check(false, TEXT("an enemy group of two ships or more, to shake"));
				Next();
				return;
			}
			FFleetGroup* Of = War->Group(Shaken);
			Of->Morale = 25.0;
			TestNumber = War->Log.Num();
			// (One of its ships lost, as if to a broadside.)
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Of->Members)
			{
				if (ASpaceRaider* Lost = Craft.Get(); Lost && Lost->IsAlive())
				{
					for (int32 Hit = 0; Hit < 4000 && Lost->IsAlive(); ++Hit)
					{
						Lost->TakeHit(250.0, Lost->GetActorLocation(), nullptr);
					}
					break;
				}
			}
			UE_LOG(LogSpaceFleet, Display, TEXT("[fleet]   %s, wavering (nerve 25), loses a ship"), *Of->Name);
			TestNote = 1;
		}
		FFleetGroup* Of = War->Group(Shaken);
		// (Told in the battle's news; the news keeps only its last forty lines.)
		const FString Breaks = Of ? FString::Printf(TEXT("%s breaks"), *Of->Name) : FString(TEXT("-"));
		const bool bBreakTold = War->Log.ContainsByPredicate([&Breaks](const FString& Line) { return Line.StartsWith(Breaks); });
		if (TestNote == 1 && Of && (Of->bBroken || bBreakTold))
		{
			// (Its own fleet captain may have rallied it already, the moment after.)
			Check(!Of->bBroken || (Of->Acting.Move == EFleetMove::FallBack && Of->Acting.Stance == ASpaceRaider::EStance::Evasive && Of->Acting.TargetGroup < 0),
				FString::Printf(TEXT("%.1f s on: %s breaks at nerve %.0f and falls back out of the fight (%s)"), T, *Of->Name, Of->Morale, *Of->Doing));
			TestNote = 2;
			TestLogAt = T;
		}
		if (TestNote == 2 && Of && T > TestLogAt + 2.0)
		{
			// (Its own fleet captain may have tried and failed just now: the fleet captain's word is tried all the same.)
			Of->RallyRest = 0.0;
			const bool bRallied = !Of->bBroken || War->Rally(Shaken, 1.0);
			Check(bRallied && !Of->bBroken && Of->Morale >= 45.0, FString::Printf(TEXT("%s is rallied: nerve %.0f, %s"), *Of->Name, Of->Morale, FSpaceFleetBattle::NerveOf(*Of)));
			TestNote = 3;
			TestLogAt = T;
		}
		if (TestNote == 3 && Of && T > TestLogAt + 6.0)
		{
			// (Its orders, or the way to them: a new one from its captain may be on its way to it.)
			const bool bOut = Of->Acting == Of->Ordered || Of->Acting.Move != EFleetMove::FallBack || Of->Ordered.Move == EFleetMove::FallBack;
			Check(!Of->bBroken && bOut && !Of->Doing.StartsWith(TEXT("BROKEN")), FString::Printf(TEXT("%s has its orders again: %s"), *Of->Name, *Of->Doing));
			for (const FFleetGroup& Each : War->Groups)
			{
				UE_LOG(LogSpaceFleet, Display, TEXT("[fleet]   %s: nerve %.0f (%s)"), *Each.Name, Each.Morale, FSpaceFleetBattle::NerveOf(Each));
			}
			Next();
		}
		if (TestNote > 0 && TestNote < 2 && T > 15.0)
		{
			Check(false, Of ? FString::Printf(TEXT("%s breaks (nerve %.0f)"), *Of->Name, Of->Morale) : FString(TEXT("the shaken group breaks")));
			Next();
		}
	}
	else if (TestPhase == 6)
	{
		// Striking colours: an enemy warship with her engines shot away, her group's nerve gone, told to strike.
		static TWeakObjectPtr<ASpaceWarship> Told;
		if (TestNote == 0)
		{
			Told = nullptr;
			for (const FFleetGroup& Each : War->Groups)
			{
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
				{
					ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
					if (!Told.IsValid() && Each.Side == 1 && Big && Big->IsAlive() && !Big->IsBeingBoarded() && !Big->HasStruck())
					{
						Told = Big;
					}
				}
			}
			if (!Told.IsValid())
			{
				Check(false, TEXT("an enemy warship to tell to strike"));
				Next();
				return;
			}
			const double Fresh = Told->StrikeChance(70.0, 1.0);
			Told->SetPart(ASpaceWarship::EPart::Engines, 0.0);
			Told->SetPart(ASpaceWarship::EPart::Guns, 0.2);
			FFleetGroup* Hers = War->Group(Told->Command.Group);
			if (Hers)
			{
				Hers->Morale = 5.0;
			}
			const double Beaten = Told->StrikeChance(0.0, 3.0);
			Check(Beaten > Fresh + 0.15 && Beaten > 0.3, FString::Printf(TEXT("%s would strike: as she was and steady %.0f%%, her engines gone and her nerve too %.0f%%"), *Told->Title(), Fresh * 100.0,
				Beaten * 100.0));
			using EDemand = FSpaceFleetBattle::EDemand;
			const EDemand Came = War->DemandSurrender(Told.Get(), 0);
			const EDemand Again = War->DemandSurrender(Told.Get(), 0);
			Check(Came == EDemand::Struck || Came == EDemand::Refused, FString::Printf(TEXT("told to strike, she %s"), Came == EDemand::Struck ? TEXT("strikes") : TEXT("refuses")));
			Check(Came == EDemand::Struck ? Again == EDemand::NoOne : Again == EDemand::TooSoon, TEXT("told again at once: no new answer"));
			if (Came != EDemand::Struck)
			{
				// (Refused: as if she had struck after all, to see the prize taken in.)
				Told->StrikeColours(0, War->Sides[0].Faction);
				++War->Struck;
			}
			TestNumber = War->Captured;
			TestNote = 1;
		}
		if (TestNote == 1 && T > 2.0)
		{
			const FFleetGroup* Now0 = Told.IsValid() ? War->Group(Told->Command.Group) : nullptr;
			Check(Told.IsValid() && Told->HasStruck() && Told->Command.Team == 0 && Now0 && Now0->Side == 0 && War->Captured > TestNumber,
				Told.IsValid() ? FString::Printf(TEXT("%s is a prize of the %s, in %s (%d struck so far)"), *Told->Title(), *War->Sides[0].Name, Now0 ? *Now0->Name : TEXT("no group"), War->Struck)
					: FString(TEXT("the struck ship is taken in")));
			Next();
		}
	}
	else if (TestPhase == 7)
	{
		// Fought to its end.
		if (T >= TestLogAt)
		{
			TestLogAt = T + 20.0;
			UE_LOG(LogSpaceFleet, Display, TEXT("[fleet]   %.0f s: strength %.0f against %.0f; destroyed %d and %d; %s"), T, War->Power(0), War->Power(1), War->Destroyed[0], War->Destroyed[1],
				War->Log.Num() > 0 ? *War->Log.Last() : TEXT(""));
		}
		// Four minutes on and still going: the fleet captain sounds the retreat, and her ship goes (as if jumping out).
		if (!War->bOver && T > 240.0 && TestNote == 0)
		{
			TestNote = 1;
			War->SoundRetreat(0, Now);
			const FVector Away = (War->CentreOf(0) - War->CentreOf(1)).GetSafeNormal(UE_SMALL_NUMBER, -Ship->GetActorForwardVector());
			Ship->PlaceInFlight(Planet, Ship->GetActorLocation() + Away * 4000000.0, Away, War->Up);
			UE_LOG(LogSpaceFleet, Display, TEXT("[fleet]   the retreat is sounded, %.0f s in"), T);
		}
		if (War->bOver || T > 420.0)
		{
			Check(War->bOver, War->bOver ? FString::Printf(TEXT("the battle is over in %.0f s: the %s have the field; lost %d and %d, %d taken"), T, *War->Sides[War->Winner].Name, War->Destroyed[0],
				War->Destroyed[1], War->Captured) : TEXT("the battle is fought to its end"));
			Ship->bTacticalMap = true;
			Next();
		}
	}
	else if (TestPhase == 8)
	{
		if (T > 1.5 && TestNote == 0)
		{
			TestNote = 1;
			Picture(TEXT("4_after"), true);
		}
		if (T > 3.0)
		{
			for (const FString& Line : War->Log)
			{
				UE_LOG(LogSpaceFleet, Display, TEXT("[fleet]   %s"), *Line);
			}
			TestPhase = 9;
		}
	}
	if (TestPhase == 9)
	{
		GetWorld()->GetWorldSettings()->SetTimeDilation(1.0f);
		UE_LOG(LogSpaceFleet, Display, TEXT("[fleet] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceFleet, Display, TEXT("[fleet] done"));
		TestPhase = 10;
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
}
