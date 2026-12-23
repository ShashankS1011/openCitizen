// Hunted: wanted by a power (its suspicion of her gone past bearing: piracy, arms, refusing its patrols, sedition), she is
// now and then hunted out in the lanes by its marshals. They come up in formation, guns quiet, take station on her
// quarter, and hail her: come quietly (pay the fine, and her name is cleared with them) or be taken the hard way. Refused
// (or no answer, or fired on, or run from), they fight, as any engagement. They come for her again in a while, as long
// as she is wanted.

#include "SpaceGameMode.h"
#include "SpaceLog.h"

#include "SpaceBattle.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceWorld.h"

int32 ASpaceGameMode::FineOwed(const ESpaceFaction By) const
{
	return 600 + FMath::RoundToInt32(Sim.SuspicionOf(By) * 20.0);
}

bool ASpaceGameMode::SendHunters(const ESpaceFaction By)
{
	if (!Ship || !Battle || Hunt.bOn || By >= ESpaceFaction::Count)
	{
		return false;
	}
	// A few of its better pilots, out from behind her, in formation and quiet until they have hailed her.
	const int32 Count = 2 + (Sim.SuspicionOf(By) > 90.0 ? 1 : 0);
	const FVector From = Ship->GetActorLocation() - Ship->GetActorForwardVector() * 2200000.0 + Ship->GetActorUpVector() * 300000.0;
	const TArray<ASpaceRaider*> Made = Battle->SpawnCraft(From, Count, By, ESpaceCraftRole::Fighter, From);
	if (Made.IsEmpty())
	{
		return false;
	}
	Hunt = FHunt();
	Hunt.bOn = true;
	Hunt.By = By;
	for (ASpaceRaider* Each : Made)
	{
		Each->SetGrade(2);
		Each->Callsign = FString::Printf(TEXT("%s marshal"), FSpaceFactions::Info(By).Short);
		Each->Command = ASpaceRaider::FCommand();
		Each->Command.bActive = true;
		Each->Command.Stance = ASpaceRaider::EStance::HoldFire;
		Each->Command.LeashCm = 0.0;
		Hunt.Marshals.Add(Each);
	}
	SpaceLog::Alarm(*this, FString::Printf(TEXT("%d %s MARSHALS ON THE SCOPE, COMING FOR YOU"), Made.Num(), *FString(FSpaceFactions::Info(By).Short).ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[hunters] %d %s marshals sent after her (suspicion %.0f)"), Made.Num(), FSpaceFactions::Info(By).Short, Sim.SuspicionOf(By));
	return true;
}

void ASpaceGameMode::AnswerHunters(const EHuntedAnswer Answer)
{
	if (!Hunt.bOn)
	{
		return;
	}
	Hunt.bOn = false;
	if (MenuStack.IsOpen())
	{
		MenuStack.Close();
	}
	const ESpaceFaction By = Hunt.By;
	const FString Whose = FString(FSpaceFactions::Info(By).Short).ToUpper();
	const int32 Fine = FineOwed(By);
	const bool bPays = Answer == EHuntedAnswer::PayFine && Economy.Spend(Fine);
	if (bPays)
	{
		Sim.Pardon(By, Factions);
		Hunt.Result = TEXT("paid");
		Economy.CrewConscience(1.0, -1.0, 0.0);
		Announce(FString::Printf(TEXT("%d CR PAID: THE %s HAVE NO MORE QUARREL WITH YOU"), Fine, *Whose));
		UE_LOG(LogTemp, Display, TEXT("[hunters] she pays the %s %d cr: no longer wanted"), *Whose, Fine);
	}
	else
	{
		Hunt.Result = TEXT("refused");
		SpaceLog::Alarm(*this, FString::Printf(TEXT("THE %s MARSHALS COME TO TAKE YOU THE HARD WAY"), *Whose));
		UE_LOG(LogTemp, Display, TEXT("[hunters] she will not come quietly"));
	}
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Hunt.Marshals)
	{
		if (ASpaceRaider* Marshal = Each.Get(); Marshal && Marshal->IsAlive())
		{
			if (bPays)
			{
				Marshal->BreakOff(); // (off home)
			}
			else
			{
				Marshal->Command = ASpaceRaider::FCommand();
				Marshal->Provoke();
			}
		}
	}
	SkirmishClock = 0.0;
	if (!bPays && Ship && Ship->HasPilot() && (!FleetWar.IsValid() || FleetWar->bOver))
	{
		if (FleetWar.IsValid())
		{
			EndEngagement();
		}
		StartSkirmish();
	}
}

void ASpaceGameMode::TickHunters(const float DeltaSeconds)
{
	if (!Ship || !Battle)
	{
		return;
	}
	if (Hunt.bOn)
	{
		Hunt.Clock += DeltaSeconds;
		bool bAny = false;
		bool bHit = false;
		double Nearest = 1.0e12;
		int32 Index = 0;
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Hunt.Marshals)
		{
			ASpaceRaider* Marshal = Each.Get();
			if (!Marshal || !Marshal->IsAlive() || Marshal->HasFled())
			{
				bHit = bHit || (Marshal && !Marshal->IsAlive());
				continue;
			}
			bAny = true;
			bHit = bHit || Marshal->WasPlayers();
			Nearest = FMath::Min(Nearest, FVector::Dist(Marshal->GetActorLocation(), Ship->GetActorLocation()));
			// Up on her quarter, two kilometres off, keeping her course.
			const FVector Off = Ship->GetActorRightVector() * (Index % 2 == 0 ? 1.0 : -1.0) * (200000.0 + 60000.0 * (Index / 2)) - Ship->GetActorForwardVector() * 80000.0;
			Marshal->Command.StationCm = Ship->GetActorLocation() + Off;
			Marshal->Command.StationVelocity = Ship->Velocity();
			Marshal->Command.FacingCm = Ship->GetActorForwardVector();
			++Index;
		}
		if (!bAny)
		{
			Hunt.bOn = false;
			if (Hunt.bHailed && MenuStack.IsOpen())
			{
				MenuStack.Close();
			}
			return;
		}
		// Close enough to talk: they hail her (once any fight she is in is over: they wait it out, off her quarter).
		const bool bBusy = FleetWar.IsValid() && !FleetWar->bOver && FleetWar->PlayerSide >= 0;
		if (!Hunt.bHailed && bBusy)
		{
			Hunt.Clock = FMath::Min(Hunt.Clock, 60.0);
		}
		if (!Hunt.bHailed && !bBusy && Nearest < 1200000.0 && !MenuStack.IsOpen())
		{
			Hunt.bHailed = true;
			Hunt.Clock = 0.0;
			const FString Whose = FSpaceFactions::Info(Hunt.By).Name;
			const int32 Fine = FineOwed(Hunt.By);
			const bool bCan = Economy.Credits() >= Fine;
			MenuOpenedFrame = GFrameCounter;
			MenuStack.Open([this, Whose, Fine, bCan](FSpaceMenuPage& Page)
			{
				Page.Title = FString::Printf(TEXT("Marshals of the %s hail you"), *Whose);
				Page.Glyph = TEXT("shield");
				Page.Subtitle = FString::Printf(TEXT("\"You are wanted by the %s. Come quietly: pay what you owe, %d cr, and you go free with your name clear. Or we take you.\""), *Whose, Fine);
				FSpaceMenuRow& Pay = Page.Add(FString::Printf(TEXT("Pay the fine (%d cr)"), Fine));
				Pay.Hint = bCan ? TEXT("no longer wanted by them, and suspected less") : TEXT("you have not the money: they will take that as a no");
				Pay.Act = [this]() { AnswerHunters(EHuntedAnswer::PayFine); };
				FSpaceMenuRow& No = Page.Add(TEXT("Refuse"));
				No.Hint = TEXT("they fight, and will come again while you are wanted");
				No.Act = [this]() { AnswerHunters(EHuntedAnswer::Refuse); };
			});
			UE_LOG(LogTemp, Display, TEXT("[hunters] the marshals hail her: %d cr"), Fine);
			return;
		}
		// Answered with guns, run from (past forty kilometres, or away by jump), the channel cut, or silence: no.
		Hunt.bMenuSeen = Hunt.bMenuSeen || (Hunt.bHailed && MenuStack.IsOpen());
		const bool bRan = Nearest > 4000000.0 || Ship->JumpState() != ASpaceShip::EJump::None;
		const bool bCut = Hunt.bHailed && Hunt.bMenuSeen && !MenuStack.IsOpen() && Hunt.Clock > 0.5;
		if (bHit || (Hunt.bHailed && (bRan || bCut || Hunt.Clock > 30.0)) || (!Hunt.bHailed && Hunt.Clock > 120.0) || Ship->IsWrecked())
		{
			AnswerHunters(EHuntedAnswer::Refuse);
		}
		return;
	}
	// Now and then, while she is out flying and wanted by someone.
	const bool bFree = bHunters && Sim.IsBuilt() && Ship->HasPilot() && !Ship->IsLanded() && Ship->JumpState() == ASpaceShip::EJump::None && !(FleetWar.IsValid() && !FleetWar->bOver)
		&& !Shakedown.bOpen && !Inspection.bOpen && !MenuStack.IsOpen();
	if (!bFree)
	{
		return;
	}
	HuntClock -= DeltaSeconds;
	if (HuntClock > 0.0)
	{
		return;
	}
	HuntClock = 500.0 + FMath::FRand() * 500.0;
	for (int32 Each = 0; Each < static_cast<int32>(ESpaceFaction::Count); ++Each)
	{
		const ESpaceFaction By = static_cast<ESpaceFaction>(Each);
		if (Sim.IsWantedBy(By) && !Sim.IsPirate(By) && SendHunters(By))
		{
			return;
		}
	}
}
