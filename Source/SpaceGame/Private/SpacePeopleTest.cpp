// A look at the people of a place, run by `python3 Tools/ue.py people`: what they do with a
// minute of their day at Fallow; a raid on the outpost on foot and how its watch and its people
// take it; and the crew told to come along, following the pilot and fighting beside them, then
// sent back aboard.

#include "SpaceGameMode.h"

#include "EngineUtils.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpacePeople, Display, All);

void ASpaceGameMode::TickPeopleTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("people"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestLogAt = 0.0;
		TestPictures = 0;
		TestNote = 0;
	};
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpacePeople, Display, TEXT("[people] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("people_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	const auto LookFrom = [this, Player](const FVector& FromM, const FVector& AtM, const float Fov)
	{
		const FVector From = Outpost->ToWorld(FromM);
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Outpost->ToWorld(AtM) - From, Outpost->GetActorUpVector()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		Player->SetViewTarget(Camera);
	};
	ASpaceCharacter::FCommands Walk;
	// Room for every body, the whole check long: how often two people near the player stand in one another, or in the player.
	{
		static double SampleClock = 0.0;
		SampleClock += DeltaSeconds;
		if (SampleClock > 0.5)
		{
			SampleClock = 0.0;
			TArray<const ASpaceNpc*> Near;
			for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
			{
				if (It->IsUpright() && FVector::Dist(It->GetActorLocation(), Walker->GetActorLocation()) < 6000.0)
				{
					Near.Add(*It);
				}
			}
			int32 Pairs = 0;
			int32 InPlayer = 0;
			for (int32 A = 0; A < Near.Num(); ++A)
			{
				const FVector Up = Near[A]->GetActorUpVector();
				for (int32 B = A + 1; B < Near.Num(); ++B)
				{
					FVector Gap = Near[B]->Feet() - Near[A]->Feet();
					Gap -= Up * FVector::DotProduct(Gap, Up);
					const bool bIn = FMath::Abs(FVector::DotProduct(Near[B]->Feet() - Near[A]->Feet(), Up)) < 150.0 && Gap.Size() < 40.0;
					Pairs += bIn ? 1 : 0;
					static int32 Told = 0;
					if (bIn && Told++ < 12)
					{
						UE_LOG(LogSpacePeople, Display, TEXT("[people]   %.0f cm apart: %s (%s%s) and %s (%s%s)"), Gap.Size(), *Near[A]->GetName(), *Near[A]->Doing(),
							Near[A]->IsAboard(Ship) ? TEXT(", aboard") : TEXT(""), *Near[B]->GetName(), *Near[B]->Doing(), Near[B]->IsAboard(Ship) ? TEXT(", aboard") : TEXT(""));
					}
				}
				FVector ToPlayer = (Walker->GetActorLocation() - Up * 90.0) - Near[A]->Feet();
				const double Rise = FVector::DotProduct(ToPlayer, Up);
				ToPlayer -= Up * Rise;
				InPlayer += FMath::Abs(Rise) < 150.0 && ToPlayer.Size() < 45.0 ? 1 : 0;
			}
			++PeopleSamples;
			PeopleOverlaps += Pairs;
			PeopleInPlayer += InPlayer;
			PeopleWorst = FMath::Max(PeopleWorst, Pairs);
		}
	}
	if (!Outpost)
	{
		Check(false, TEXT("there is an outpost to watch"));
		TestPhase = 9;
	}

	if (TestPhase == 0)
	{
		// --- a minute of their day.
		if (TestNote == 0)
		{
			PeopleWere.Reset();
			for (AActor* Each : Outpost->Folk())
			{
				const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
				PeopleWere.Add(Npc ? Npc->FloorPoint() : FVector::ZeroVector);
			}
			Check(Outpost->NavNodes().Num() > 20, FString::Printf(TEXT("the outpost's walks make a net of %d points"), Outpost->NavNodes().Num()));
			TestNote = 1;
		}
		LookFrom(FVector(-14.0, 6.0, 3.2), FVector(40.0, 0.0, 1.5), 75.f);
		if (TestNote == 1 && T > 5.0)
		{
			Picture(TEXT("1_morning"));
			TestNote = 2;
		}
		else if (TestNote == 2 && T > 40.0)
		{
			Picture(TEXT("2_a_while_later"));
			TestNote = 3;
		}
		else if (TestNote == 3 && T > 75.0)
		{
			int32 Moved = 0;
			int32 Sat = 0;
			int32 Away = 0;
			int32 Index = 0;
			for (AActor* Each : Outpost->Folk())
			{
				const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
				if (Npc && PeopleWere.IsValidIndex(Index))
				{
					Moved += FVector::Dist(Npc->FloorPoint(), PeopleWere[Index]) > 300.0 ? 1 : 0;
					Sat += Npc->IsSitting() ? 1 : 0;
					Away += Npc->IsAway() ? 1 : 0;
					UE_LOG(LogSpacePeople, Display, TEXT("[people]   %s (%s): %s%s"), *Npc->Name(), *Npc->Job(), *Npc->Doing(), Npc->IsAway() ? TEXT(" (away)") : TEXT(""));
				}
				++Index;
			}
			Check(Moved >= 5, FString::Printf(TEXT("in 75 s, %d of %d people have gone somewhere else; %d are sat down, %d are away"), Moved, Outpost->Folk().Num(), Sat, Away));
			Picture(TEXT("3_later_still"));
			TestNote = 4;
			TestLogAt = T;
		}
		else if (TestNote == 4 && T > TestLogAt + 1.5)
		{
			Next();
		}
	}
	else if (TestPhase == 1)
	{
		// --- raiders come in on foot; the watch turns out; everyone else gets out of the way.
		if (TestNote == 0)
		{
			const int32 Came = StartGroundRaid(Outpost, 4);
			Check(Came == 4 && RaidWatch.Num() >= 1, FString::Printf(TEXT("%d raiders come in on Fallow; %d more of the watch turn out"), Came, RaidWatch.Num()));
			TestLow = 0.0;
			TestNote = 1;
		}
		// From above the way in, looking along the line of the fight.
		const FVector Gate = Outpost->GetActorTransform().InverseTransformPositionNoScale(Outpost->Gate()) / 100.0;
		const FVector Out = FVector(Gate.X, Gate.Y, 0.0).GetSafeNormal();
		LookFrom(Gate + Out * 6.0 + FVector(-Out.Y, Out.X, 0.0) * 34.0 + FVector(0.0, 0.0, 16.0), Gate + Out * 12.0, 70.f);
		int32 Raiders = 0;
		int32 Watch = 0;
		int32 Hiding = 0;
		for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
		{
			Raiders += IsValid(Each) && !Each->IsDead() ? 1 : 0;
		}
		for (AActor* Each : Outpost->Folk())
		{
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
			Hiding += Npc && !Npc->IsFighter() && !Npc->IsDead() && Npc->Doing() == TEXT("keeping their head down") ? 1 : 0;
			Watch += Npc && Npc->IsFighter() && !Npc->IsDead() ? 1 : 0;
		}
		for (const TObjectPtr<ASpaceNpc>& Each : RaidWatch)
		{
			Watch += IsValid(Each) && !Each->IsDead() ? 1 : 0;
		}
		TestLow = FMath::Max(TestLow, static_cast<double>(Hiding));
		if (T >= TestLogAt)
		{
			TestLogAt = T + 5.0;
			UE_LOG(LogSpacePeople, Display, TEXT("[people] %.0f s: %d raiders standing, %d of the watch, %d people keeping their heads down"), T, Raiders, Watch, Hiding);
		}
		if (TestNote == 1 && T > 14.0)
		{
			Picture(TEXT("4_raid"));
			TestNote = 2;
		}
		else if (TestNote == 2 && T > 26.0)
		{
			Picture(TEXT("5_raid"));
			TestNote = 3;
		}
		else if (TestNote == 3 && (RaidPlace < 0 || T > 170.0))
		{
			Check(RaidPlace < 0 && Watch >= 1, FString::Printf(TEXT("the raid was over in %.0f s with %d of the watch still standing"), T, Watch));
			Check(TestLow >= 3.0, FString::Printf(TEXT("%.0f of the people ran for it and kept their heads down"), TestLow));
			TestNote = RaidPlace < 0 ? 4 : 7;
			TestLow = T;
		}
		else if (TestNote == 4)
		{
			// A second party: its leader and another shot down at once (as by the watch's fire), a third badly hurt. The
			// rest break: the hurt one gives himself up, the other runs; and the raid is soon over.
			const int32 Came = StartGroundRaid(Outpost, 4);
			if (Came < 4)
			{
				Check(false, TEXT("a second raid comes in"));
				TestNote = 7;
				return;
			}
			for (int32 Index = 0; Index < 2; ++Index)
			{
				RaidFolk[Index]->TakeHit(1.0e4, RaidFolk[Index]->GetActorLocation(), nullptr);
			}
			RaidFolk[2]->TakeHit(RaidFolk[2]->HealthLeft() * 0.8, RaidFolk[2]->GetActorLocation(), nullptr);
			TestNote = 5;
			TestLow = T;
		}
		else if (TestNote == 5 && (bRaidBroken || T > TestLow + 15.0))
		{
			bool bOut = true;
			for (int32 Index = 2; Index < RaidFolk.Num(); ++Index)
			{
				bOut = bOut && (!IsValid(RaidFolk[Index]) || RaidFolk[Index]->IsOutOfIt() || RaidFolk[Index]->IsFleeing());
			}
			Check(bRaidBroken && bOut, FString::Printf(TEXT("%.0f s after its leader and another went down, the second party breaks: %d give themselves up, the rest run"), T - TestLow, RaidTaken));
			TestNote = 6;
		}
		else if (TestNote == 6 && (RaidPlace < 0 || T > TestLow + 60.0))
		{
			Check(RaidPlace < 0, FString::Printf(TEXT("the broken raid is over %.0f s after it came in"), T - TestLow));
			TestNote = 7;
		}
		else if (TestNote == 7)
		{
			Player->SetViewTarget(Walker);
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		// --- the crew told to come along: down the ramp, after the pilot, into a fight, and home again.
		const auto Mates = [this]()
		{
			TArray<ASpaceNpc*> Out;
			for (const TPair<FString, TObjectPtr<ASpaceNpc>>& Each : CrewAboard)
			{
				if (IsValid(Each.Value) && !Each.Value->IsDead())
				{
					Out.Add(Each.Value);
				}
			}
			return Out;
		};
		if (TestNote == 0 && T > 0.5)
		{
			Economy.Pay(20000);
			int32 Hired = 0;
			for (const int32 Place : {FSpaceSystem::Station, FSpaceSystem::Outpost, FSpaceSystem::Anchorage, FSpaceSystem::Meridian})
			{
				TArray<FString> Wanted;
				for (const FSpaceCrew* Each : Economy.ForHire(Place))
				{
					if (Each->Role == FSpaceCrew::ERole::Security && Hired + Wanted.Num() < 2)
					{
						Wanted.Add(Each->Name);
					}
				}
				for (const FString& Name : Wanted)
				{
					Hired += Economy.Hire(Place, Name) ? 1 : 0;
				}
			}
			Check(Hired == 2, FString::Printf(TEXT("hired %d security"), Hired));
			// The pilot out on the ground, twenty paces off her ramp.
			const FVector Foot = Ship->FromShipM(Ship->RampFootM());
			const FVector Off = Foot - Ship->GetActorForwardVector() * 900.0;
			Walker->Place(Planet, planet::normalized(PlanetUnreal::ToPlanetPosition(Off)), planet::normalized(PlanetUnreal::ToPlanetPosition(-Ship->GetActorForwardVector() * 100.0)));
			TestNote = 1;
		}
		else if (TestNote == 1 && T > 3.0)
		{
			int32 Slot = 0;
			for (ASpaceNpc* Each : Mates())
			{
				Each->SetFollowSlot(Slot++);
				Each->SetOrder(ASpaceNpc::EOrder::Follow);
			}
			Check(Slot == 2, FString::Printf(TEXT("%d of the crew told to come along"), Slot));
			TestNote = 2;
		}
		else if (TestNote == 2 && T > 28.0)
		{
			int32 With = 0;
			for (const ASpaceNpc* Each : Mates())
			{
				With += Each->IsOutWithPlayer() && FVector::Dist(Each->GetActorLocation(), Walker->GetActorLocation()) < 700.0 ? 1 : 0;
			}
			Check(With == 2, FString::Printf(TEXT("%d of them have come down the ramp and stand by the pilot"), With));
			Picture(TEXT("6_squad"));
			TestNote = 3;
		}
		else if (TestNote == 3 && T > 30.0 && T < 44.0)
		{
			Walk.Forward = 1.0; // off across the pad, with them behind
		}
		else if (TestNote == 3 && T >= 46.0)
		{
			int32 With = 0;
			double Farthest = 0.0;
			for (const ASpaceNpc* Each : Mates())
			{
				const double Far = FVector::Dist(Each->GetActorLocation(), Walker->GetActorLocation());
				With += Each->IsOutWithPlayer() && Far < 900.0 ? 1 : 0;
				Farthest = FMath::Max(Farthest, Far);
			}
			Check(With == 2, FString::Printf(TEXT("after a walk of fourteen seconds they are still with the pilot (the farther is %.1f m off)"), Farthest / 100.0));
			Picture(TEXT("7_squad_walked"));
			// Out into the open beyond the way in, where there is room for a fight (the crew catch up).
			const FVector Middle = Outpost->GetActorLocation();
			const FVector Gate = Outpost->Gate();
			const FVector Out = (Gate - Middle - Outpost->GetActorUpVector() * FVector::DotProduct(Gate - Middle, Outpost->GetActorUpVector())).GetSafeNormal();
			Walker->Place(Planet, planet::normalized(PlanetUnreal::ToPlanetPosition(Gate + Out * 3000.0)), planet::normalized(PlanetUnreal::ToPlanetPosition(Out * 100.0)));
			TestNote = 31;
			TestLogAt = T;
		}
		else if (TestNote == 31 && T > TestLogAt + 14.0)
		{
			// And trouble: two raiders, put down a little way off.
			const planet::TerrainModel& Terrain = Planet->Terrain();
			for (int32 Index = 0; Index < 2; ++Index)
			{
				const FVector Up = Walker->GetActorUpVector();
				const FVector Ahead = Walker->GetActorForwardVector();
				const FVector At = Walker->GetActorLocation() + Ahead * 3600.0 + FVector::CrossProduct(Up, Ahead) * (Index == 0 ? -600.0 : 600.0);
				const planet::Vec3d Dir = planet::normalized(PlanetUnreal::ToPlanetPosition(At));
				ASpaceNpc* Raider = GetWorld()->SpawnActor<ASpaceNpc>();
				Raider->Stand(Index == 0 ? TEXT("worker") : TEXT("traveller"), 7700 + Index, PlanetUnreal::Position(Dir * (Terrain.radiusM() + FMath::Max(Terrain.heightAt(Dir), 0.0))), -Ahead,
					PlanetUnreal::Direction(Dir), -1);
				Raider->Arm(Battle, Planet, 7700 + Index);
				FSpacePerson& Who = Factions.Stranger(ESpaceFaction::Kites, 1, TEXT("raider"), TEXT("worker"), 7700 + Index);
				Raider->Bind(Who.Id, Who.Name, Factions.RankName(Who));
				RaidFolk.Add(Raider);
			}
			TestCredits = static_cast<int32>(Walker->HealthShare() * 100.0);
			TestNote = 4;
			TestLogAt = T;
		}
		else if (TestNote == 4)
		{
			int32 Raiders = 0;
			for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
			{
				Raiders += IsValid(Each) && !Each->IsDead() ? 1 : 0;
			}
			if (TestPictures == 0 && T > TestLogAt + 6.0)
			{
				// (From behind and above the pilot, to see the crew and who they are shooting at.)
				const FVector Up = Walker->GetActorUpVector();
				const FVector From = Walker->GetActorLocation() - Walker->GetActorForwardVector() * 900.0 + Up * 420.0;
				Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Walker->GetActorLocation() + Walker->GetActorForwardVector() * 1500.0 - From, Up).Rotator());
				Camera->GetCameraComponent()->SetFieldOfView(75.f);
				Player->SetViewTarget(Camera);
				TestPictures = 1;
				TestLow = T + 1.2;
			}
			else if (TestPictures == 1 && T > TestLow)
			{
				Picture(TEXT("8_squad_fighting"));
				TestPictures = 2;
			}
			else if (TestPictures == 2 && T > TestLow + 1.0)
			{
				Player->SetViewTarget(Walker);
				TestPictures = 3;
			}
			if (Raiders == 0 || T > TestLogAt + 100.0)
			{
				Check(Raiders == 0 && Mates().Num() >= 1, FString::Printf(TEXT("the crew fought two raiders without the pilot firing a shot: %d raiders left after %.0f s, %d crew standing, the pilot at %.0f%%"), Raiders,
					T - TestLogAt, Mates().Num(), Walker->HealthShare() * 100.0));
				for (ASpaceNpc* Each : Mates())
				{
					Each->SetOrder(ASpaceNpc::EOrder::Post);
				}
				RaidFolk.Reset();
				TestNote = 5;
				TestLogAt = T;
			}
		}
		else if (TestNote == 5 && T > TestLogAt + 75.0)
		{
			int32 Home = 0;
			for (const ASpaceNpc* Each : Mates())
			{
				Home += Each->IsAboard(Ship) ? 1 : 0;
			}
			Check(Home == Mates().Num() && Home >= 1, FString::Printf(TEXT("sent back, %d of %d are aboard again"), Home, Mates().Num()));
			Next();
		}
	}
	else
	{
		Check(PeopleSamples > 20 && PeopleOverlaps <= PeopleSamples / 10 && PeopleWorst <= 1 && PeopleInPlayer == 0,
			FString::Printf(TEXT("nobody stands in anybody else: %d samples, %d people standing in one another in all (at worst %d at once), %d in the player"), PeopleSamples,
				PeopleOverlaps, PeopleWorst, PeopleInPlayer));
		UE_LOG(LogSpacePeople, Display, TEXT("[people] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpacePeople, Display, TEXT("[people] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Walker->Script = Walk;
}
