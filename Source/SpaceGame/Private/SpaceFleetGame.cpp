// A fleet battle where the player is (the battle itself is SpaceFleet.cpp): ticking it, the command view (U), and the
// player's orders.
//
// The command view is the battle itself, seen from a camera above it that the player moves about (W A S D along the
// battle's plane, Q E round it, the mouse wheel or R F in and out, Z X tilt; Space back to the selected group). Over
// the 3D view: the battle's plane as a faint grid, each ship marked (the player's side in its colour, the enemy red)
// with a stalk down to the plane to show how high or low it is, each group named, the selected group's orders drawn
// (its target, the point it makes for, its formation's places). Enemy ships the fleet does not see are not shown at
// all. A click on one of the player's ships picks its group (or 1-9); a right click on an enemy ship sets it on that
// ship's group, on open space sends it there. Orders by key as before (F1 move, F2 formation, F3 stance, F4 target,
// F5 strike craft, F6 board, F7 their call, F8 retreat, F9 captains' special orders), P slows time for thinking. Beside it, the order of battle.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "SpaceFleet.h"
#include "SpacePaint.h"
#include "SpaceShip.h"
#include "SpaceUi.h"
#include "SpaceHudArt.h"
#include "SpaceWarship.h"

namespace SpaceFleetView
{
	constexpr float PanelW = 520.f;

	// A line that is truly faint (the canvas's own lines are drawn solid whatever their alpha): a thin quad.
	void Faint(const FSpacePaint& Paint, const FVector2D& A, const FVector2D& B, const FLinearColor& Colour, const float Width = 1.f)
	{
		const FVector2D Along = (B - A).GetSafeNormal();
		const FVector2D Side = FVector2D(-Along.Y, Along.X) * Width * 0.5f;
		Paint.Triangle(A - Side, A + Side, B + Side, Colour);
		Paint.Triangle(A - Side, B + Side, B - Side, Colour);
	}
}

FVector ASpaceGameMode::FCommandView::CameraAt() const
{
	const FVector Flat = Ahead0 * FMath::Cos(Yaw) + Right0 * FMath::Sin(Yaw);
	const FVector Up = FVector::CrossProduct(Ahead0, Right0).GetSafeNormal();
	return Focus + (-Flat * FMath::Cos(Pitch) + Up * FMath::Sin(Pitch)) * Distance;
}

bool ASpaceGameMode::FleetSees(const FVector& At, const int32 Side) const
{
	if (!FleetWar.IsValid() || Side == FleetWar->PlayerSide)
	{
		return true;
	}
	if (Ship && FVector::Dist(Ship->GetActorLocation(), At) < 1500000.0)
	{
		return true;
	}
	for (const FFleetGroup& Each : FleetWar->Groups)
	{
		if (Each.Side != FleetWar->PlayerSide)
		{
			continue;
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (Craft.IsValid() && Craft->IsAlive() && FVector::Dist(Craft->GetActorLocation(), At) < (Craft->IsCapital() ? 3500000.0 : 1500000.0))
			{
				return true;
			}
		}
	}
	return false;
}

FSpaceFleetBattle& ASpaceGameMode::StartFleetBattle(const FVector& CentreCm, const FVector& Up)
{
	FleetWar = MakeShared<FSpaceFleetBattle>();
	FleetWar->Begin(Battle, Ship, CentreCm, Up, static_cast<uint32>(FPlatformTime::Cycles()));
	// The player's own ship in boardings: helpless, she can be boarded (and is fought for on foot); her security can be sent across.
	FleetWar->PlayerBoardable = [this]()
	{
		return Ship && Ship->Class().bWalkIn && !Ship->IsLanded() && Boarders.IsEmpty() && Ship->Shield() < 0.05 && (Ship->SpeedMps() < 70.0 || Ship->HullLevel() < 0.3);
	};
	FleetWar->BoardPlayer = [this](const int32 Troops, const ESpaceFaction Faction, const int32 Grade) { StartBoarding(Troops, Faction, FMath::Clamp(Grade, 1, 3)); };
	FleetWar->PlayersParty = [this]() { return PartyAvailable(); };
	FleetWar->SendPlayersParty = [this](ASpaceWarship* Prize, const int32 Side) { return SendBoardingParty(Prize, Side); };
	FleetSelected = -1;
	CommandView = FCommandView();
	CommandView.Focus = CentreCm;
	return *FleetWar;
}

void ASpaceGameMode::TickFleetBattle(const float DeltaSeconds)
{
	if (!FleetWar.IsValid())
	{
		if (Ship)
		{
			Ship->bFleetBattle = false;
			Ship->bTacticalMap = false;
			Ship->FleetOrders.Reset();
			Ship->FleetTarget = nullptr;
		}
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	War.Tick(DeltaSeconds, GetWorld()->GetTimeSeconds());
	for (const FString& Said : War.TakeNews())
	{
		Announce(Said.ToUpper());
	}
	SettleWorldBattle();
	if (Ship)
	{
		Ship->bFleetBattle = !War.bOver;
		// Under someone else's command: their orders, and what they have put the player's ship on, on her HUD.
		const FFleetGroup* Mine = War.Group(War.PlayerGroup);
		Ship->FleetOrders = War.PlayerPost != EFleetPost::FleetCaptain && !War.bOver ? War.OrdersForPlayer : FString();
		Ship->FleetTarget = War.PlayerPost != EFleetPost::FleetCaptain && Mine ? Mine->Target : nullptr;
	}
	TickCommandView(DeltaSeconds);
	FleetOrderKeys();
	// Over: the view closes after a while, and the battle with it.
	if (War.bOver)
	{
		if (EngagementOverAt <= 0.0)
		{
			SettleMayday();
		}
		EngagementOverAt = EngagementOverAt <= 0.0 ? GetWorld()->GetTimeSeconds() : EngagementOverAt;
		if (GetWorld()->GetTimeSeconds() - EngagementOverAt > 20.0 && !bFleetTest)
		{
			EndEngagement();
		}
	}
}

void ASpaceGameMode::TickCommandView(const float DeltaSeconds)
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const bool bWant = Ship && Ship->bTacticalMap && FleetWar.IsValid();
	FSpaceFleetBattle* War = FleetWar.Get();
	// Opened: the camera behind the player's fleet, high, looking over it at the enemy, far enough back to take in both.
	if (bWant && !CommandView.bOpen && War)
	{
		const FVector Ours = War->CentreOf(FMath::Max(War->PlayerSide, 0));
		const FVector Theirs = War->CentreOf(War->PlayerSide == 1 ? 0 : 1);
		FVector Toward = (Theirs - Ours) - War->Up * FVector::DotProduct(Theirs - Ours, War->Up);
		Toward = Toward.GetSafeNormal(UE_SMALL_NUMBER, Ship->GetActorForwardVector());
		CommandView.Ahead0 = Toward;
		CommandView.Right0 = FVector::CrossProduct(War->Up, Toward).GetSafeNormal();
		CommandView.Yaw = 0.0;
		CommandView.Pitch = 0.85;
		CommandView.Focus = Ours + (Theirs - Ours) * 0.45;
		CommandView.Distance = FMath::Clamp(FVector::Dist(Ours, Theirs) * 1.9, 2000000.0, 14000000.0);
		CommandView.bOpen = true;
		if (!CommandCamera)
		{
			CommandCamera = GetWorld()->SpawnActor<ACameraActor>();
			CommandCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
		}
		CommandCamera->GetCameraComponent()->SetFieldOfView(62.f);
		if (Player)
		{
			Player->SetViewTarget(CommandCamera);
			Player->SetShowMouseCursor(true);
		}
	}
	// Closed: back to the ship, and everything shown again.
	if (!bWant && CommandView.bOpen)
	{
		CommandView.bOpen = false;
		if (CommandView.bSlow)
		{
			CommandView.bSlow = false;
			GetWorld()->GetWorldSettings()->SetTimeDilation(1.0f);
		}
		if (Player && Ship)
		{
			Player->SetViewTarget(Ship);
			Player->SetShowMouseCursor(false);
		}
		for (const FFleetGroup& Each : War ? War->Groups : TArray<FFleetGroup>())
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				if (Craft.IsValid())
				{
					Craft->SetActorHiddenInGame(false);
				}
			}
		}
		return;
	}
	if (!CommandView.bOpen || !War)
	{
		return;
	}
	// Moving it about (in real time: slowing the battle does not slow the camera).
	const double Dt = DeltaSeconds / FMath::Max(GetWorld()->GetWorldSettings()->TimeDilation, 0.05f);
	const auto Held = [Player](const FKey& Key) { return Player && Player->IsInputKeyDown(Key) ? 1.0 : 0.0; };
	const auto Pressed = [Player](const FKey& Key) { return Player && Player->WasInputKeyJustPressed(Key); };
	const FVector Up = War->Up;
	const FVector Flat = CommandView.Ahead0 * FMath::Cos(CommandView.Yaw) + CommandView.Right0 * FMath::Sin(CommandView.Yaw);
	const FVector Side = FVector::CrossProduct(Up, Flat);
	const double Pan = CommandView.Distance * 0.7 * Dt * (Held(EKeys::LeftShift) > 0.0 ? 2.5 : 1.0);
	CommandView.Focus += (Flat * (Held(EKeys::W) - Held(EKeys::S)) + Side * (Held(EKeys::D) - Held(EKeys::A))) * Pan;
	CommandView.Yaw += (Held(EKeys::E) - Held(EKeys::Q)) * 1.2 * Dt;
	CommandView.Pitch = FMath::Clamp(CommandView.Pitch + (Held(EKeys::X) - Held(EKeys::Z)) * 0.8 * Dt, 0.12, 1.45);
	double Zoom = (Held(EKeys::F) - Held(EKeys::R)) * 1.2 * Dt;
	Zoom += Pressed(EKeys::MouseScrollDown) ? 0.15 : Pressed(EKeys::MouseScrollUp) ? -0.15 : 0.0;
	CommandView.Distance = FMath::Clamp(CommandView.Distance * FMath::Exp(Zoom), 30000.0, 20000000.0);
	// Back to the selected group.
	if (Pressed(EKeys::SpaceBar))
	{
		if (const FFleetGroup* Picked = War->Group(FleetSelected))
		{
			CommandView.Focus = Picked->Anchor;
		}
	}
	// Time slowed, to think.
	if (Pressed(EKeys::P))
	{
		CommandView.bSlow = !CommandView.bSlow;
		GetWorld()->GetWorldSettings()->SetTimeDilation(CommandView.bSlow ? 0.15f : 1.0f);
		Announce(CommandView.bSlow ? TEXT("TIME SLOWED") : TEXT("TIME AT ITS PACE"));
	}
	const FVector At = CommandView.CameraAt();
	CommandCamera->SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(CommandView.Focus - At, Up).Rotator());
	// What the fleet does not see is not shown.
	for (const FFleetGroup& Each : War->Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (Craft.IsValid())
			{
				Craft->SetActorHiddenInGame(!FleetSees(Craft->GetActorLocation(), Each.Side));
			}
		}
	}
}

void ASpaceGameMode::FleetOrderKeys()
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player || !Ship || !FleetWar.IsValid() || MenuStack.IsOpen())
	{
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	if (Ship->HasPilot() && Player->WasInputKeyJustPressed(EKeys::U))
	{
		if (War.PlayerSide < 0)
		{
			// (A fight she is only watching: nobody's orders are hers to give.)
			Announce(TEXT("YOU HAVE NO PART IN THIS FIGHT: FIRE ON EITHER SIDE TO TAKE ONE"));
		}
		else
		{
			Ship->bTacticalMap = !Ship->bTacticalMap;
		}
	}
	if (Ship->HasPilot() && !Ship->bTacticalMap && War.PlayerSide >= 0 && Player->WasInputKeyJustPressed(EKeys::X))
	{
		// Hailing her locked target: strike your colours (a fighter: give it up and go).
		using EDemand = FSpaceFleetBattle::EDemand;
		ASpaceRaider* Told = Ship->LockedRaider();
		const ASpaceWarship* Big = Cast<ASpaceWarship>(Told);
		const FString Them = Big ? Big->Title().ToUpper() : FString(TEXT("THE FIGHTER"));
		if (!Told || !Told->IsAlive())
		{
			Announce(TEXT("NOBODY LOCKED TO HAIL"));
		}
		else if (FVector::Dist(Told->GetActorLocation(), Ship->GetActorLocation()) > 3000000.0)
		{
			Announce(FString::Printf(TEXT("%s IS OUT OF HAILING RANGE"), *Them));
		}
		else
		{
			switch (War.DemandSurrender(Told, War.PlayerSide))
			{
			case EDemand::Struck: Announce(FString::Printf(TEXT("%s STRIKES HER COLOURS: SHE IS YOURS"), *Them)); break;
			case EDemand::Ran: Announce(TEXT("THE FIGHTER GIVES IT UP AND RUNS")); break;
			case EDemand::Refused: Announce(Big ? FString::Printf(TEXT("%s REFUSES: \"COME AND TAKE HER\""), *Them) : FString(TEXT("THE PILOT TELLS YOU WHERE TO GO"))); break;
			case EDemand::TooSoon: Announce(TEXT("THEY HAVE GIVEN YOU THEIR ANSWER")); break;
			default: Announce(FString::Printf(TEXT("%s IS NOT YOURS TO HAIL"), *Them)); break;
			}
		}
	}
	if (!Ship->bTacticalMap || !CommandView.bOpen)
	{
		return;
	}
	// The groups the player can order, in order: picked by number.
	TArray<int32> Mine;
	for (const FFleetGroup& Each : War.Groups)
	{
		if (War.CanOrder(Each.Id))
		{
			Mine.Add(Each.Id);
		}
	}
	static const FKey Numbers[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine};
	for (int32 Index = 0; Index < 9 && Index < Mine.Num(); ++Index)
	{
		if (Player->WasInputKeyJustPressed(Numbers[Index]))
		{
			FleetSelected = Mine[Index];
		}
	}
	// The ship under the mouse (as seen on the screen): ours, or an enemy the fleet sees.
	float MouseX = 0.f;
	float MouseY = 0.f;
	const bool bMouse = Player->GetMousePosition(MouseX, MouseY);
	const FVector2D Mouse(MouseX, MouseY);
	const auto Under = [&](const bool bOurs)
	{
		int32 Best = -1;
		double BestFar = 40.0;
		for (const FFleetGroup& Each : War.Groups)
		{
			if ((Each.Side == War.PlayerSide) != bOurs)
			{
				continue;
			}
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				FVector2D Screen;
				if (!Craft.IsValid() || !Craft->IsAlive() || !FleetSees(Craft->GetActorLocation(), Each.Side) || !Player->ProjectWorldLocationToScreen(Craft->GetActorLocation(), Screen))
				{
					continue;
				}
				const double Far = FVector2D::Distance(Screen, Mouse) * (Craft->IsCapital() ? 0.6 : 1.0);
				if (Far < BestFar)
				{
					BestFar = Far;
					Best = Each.Id;
				}
			}
		}
		return Best;
	};
	if (bMouse && Player->WasInputKeyJustPressed(EKeys::LeftMouseButton))
	{
		const int32 Picked = Under(true);
		FleetSelected = Picked >= 0 && War.CanOrder(Picked) ? Picked : FleetSelected;
	}
	FFleetGroup* Selected = War.Group(FleetSelected);
	if (!Selected || !War.CanOrder(FleetSelected))
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	FFleetOrders Orders = Selected->Ordered;
	bool bChanged = false;
	TArray<int32> Foes;
	for (const FFleetGroup& Each : War.Groups)
	{
		bool bSeen = false;
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			bSeen |= Craft.IsValid() && Craft->IsAlive() && FleetSees(Craft->GetActorLocation(), Each.Side);
		}
		if (Each.Side != War.PlayerSide && bSeen)
		{
			Foes.Add(Each.Id);
		}
	}
	if (bMouse && Player->WasInputKeyJustPressed(EKeys::RightMouseButton))
	{
		const int32 Foe = Under(false);
		if (Foe >= 0)
		{
			// On an enemy: at it.
			Orders.TargetGroup = Foe;
			if (Selected->bSquadron)
			{
				Orders.Strike = EFleetStrike::Strike;
			}
			else if (Orders.Move == EFleetMove::Hold || Orders.Move == EFleetMove::ToPoint)
			{
				Orders.Move = EFleetMove::Advance;
			}
			bChanged = true;
		}
		else if (!Selected->bSquadron)
		{
			// On open space: there, on the plane through the group (a point in space, at its height).
			FVector From;
			FVector Way;
			if (Player->DeprojectMousePositionToWorld(From, Way))
			{
				const double Down = FVector::DotProduct(Way, War.Up);
				if (FMath::Abs(Down) > 1.0e-3)
				{
					const double Along = FVector::DotProduct(Selected->Anchor - From, War.Up) / Down;
					if (Along > 0.0)
					{
						Orders.Move = EFleetMove::ToPoint;
						Orders.Point = From + Way * Along;
						bChanged = true;
					}
				}
			}
		}
	}
	if (Player->WasInputKeyJustPressed(EKeys::F1) && !Selected->bSquadron)
	{
		static const EFleetMove Cycle[] = {EFleetMove::Hold, EFleetMove::Advance, EFleetMove::FallBack, EFleetMove::Follow, EFleetMove::FlankLeft, EFleetMove::FlankRight};
		int32 Now_ = 0;
		for (int32 Index = 0; Index < 6; ++Index)
		{
			Now_ = Cycle[Index] == Orders.Move ? Index : Now_;
		}
		Orders.Move = Cycle[(Now_ + 1) % 6];
		bChanged = true;
	}
	if (Player->WasInputKeyJustPressed(EKeys::F2))
	{
		Orders.Formation = static_cast<EFleetFormation>((static_cast<int32>(Orders.Formation) + 1) % static_cast<int32>(EFleetFormation::Count));
		bChanged = true;
	}
	if (Player->WasInputKeyJustPressed(EKeys::F3))
	{
		Orders.Stance = static_cast<ASpaceRaider::EStance>((static_cast<int32>(Orders.Stance) + 1) % 4);
		bChanged = true;
	}
	if (Player->WasInputKeyJustPressed(EKeys::F4) && Foes.Num() > 0)
	{
		const int32 Index = Foes.IndexOfByKey(Orders.TargetGroup);
		Orders.TargetGroup = Foes[(Index + 1) % Foes.Num()];
		bChanged = true;
	}
	if (Player->WasInputKeyJustPressed(EKeys::F5) && Selected->bSquadron)
	{
		Orders.Strike = static_cast<EFleetStrike>((static_cast<int32>(Orders.Strike) + 1) % static_cast<int32>(EFleetStrike::Count));
		if ((Orders.Strike == EFleetStrike::Patrol || Orders.Strike == EFleetStrike::Escort) && Orders.GuardGroup < 0)
		{
			Orders.GuardGroup = War.PlayerGroup;
		}
		bChanged = true;
	}
	if (Player->WasInputKeyJustPressed(EKeys::F6) && !Selected->bSquadron)
	{
		Orders.BoardGroup = Orders.BoardGroup >= 0 ? -1 : Orders.TargetGroup;
		bChanged = true;
	}
	if (Player->WasInputKeyJustPressed(EKeys::F8) && War.PlayerPost == EFleetPost::FleetCaptain)
	{
		War.SoundRetreat(War.PlayerSide, Now);
		Announce(TEXT("THE RETREAT IS SOUNDED: ALL GROUPS FALL BACK, FIGHTERS HOME"));
	}
	if (Player->WasInputKeyJustPressed(EKeys::F10) && War.PlayerPost == EFleetPost::FleetCaptain)
	{
		// The troops down on the place under siege (if there is ground here to put them on).
		if (WorldBattlePlace >= 0 && SiteOf(WorldBattlePlace) && !bAssaultTried && Factions.Owner(WorldBattlePlace) != War.Sides[War.PlayerSide].Faction)
		{
			bTroopsOrdered = true;
			Announce(FString::Printf(TEXT("TROOPS DOWN AT %s: THE DROPSHIP IS ON ITS WAY"), *Spoken(WorldBattlePlace).ToUpper()));
		}
		else if (bAssaultTried && AssaultWaves == 1 && TroopsAboard == 0 && !bSecondWaveOrdered)
		{
			// Again, the first wave down: the second.
			bSecondWaveOrdered = true;
			Announce(FString::Printf(TEXT("A SECOND WAVE FOR %s: THE DROPSHIP IS ON ITS WAY"), *Spoken(WorldBattlePlace).ToUpper()));
		}
		else
		{
			Announce(bAssaultTried ? (TroopsAboard > 0 ? TEXT("THE DROPSHIP IS STILL ON ITS WAY DOWN") : TEXT("THERE ARE NO MORE TROOPS TO SEND"))
				: TEXT("THERE IS NO GROUND HERE TO PUT TROOPS ON"));
		}
	}
	if (Player->WasInputKeyJustPressed(EKeys::F11) && War.PlayerPost == EFleetPost::FleetCaptain && Selected->Side == War.PlayerSide && !Selected->bPlayers)
	{
		// Rally the group: the fleet captain's own word to it (the surer the higher she stands, and the nearer her ship is).
		const bool bNear = Ship && FVector::Dist(Ship->GetActorLocation(), Selected->Anchor) < 1500000.0;
		const double Chance = 0.45 + 0.1 * FMath::Min(Factions.Rank(), 3) + (bNear ? 0.15 : 0.0);
		if (Selected->RallyRest > 0.0)
		{
			Announce(FString::Printf(TEXT("%s WILL NOT HEAR IT AGAIN SO SOON"), *Selected->Name.ToUpper()));
		}
		else if (!Selected->bBroken && Selected->Morale >= 50.0)
		{
			Announce(FString::Printf(TEXT("%s IS STEADY ENOUGH"), *Selected->Name.ToUpper()));
		}
		else
		{
			Announce(War.Rally(Selected->Id, Chance) ? FString::Printf(TEXT("%s RALLIES TO YOUR CALL"), *Selected->Name.ToUpper())
				: FString::Printf(TEXT("%s WILL NOT RALLY"), *Selected->Name.ToUpper()));
		}
	}
	if (Player->WasInputKeyJustPressed(EKeys::F9) && !Selected->bSquadron)
	{
		// The captains' special orders, to every ship of the group.
		const int32 GroupId = FleetSelected;
		MenuOpenedFrame = GFrameCounter;
		MenuStack.Open([this, GroupId](FSpaceMenuPage& Page)
		{
			FSpaceFleetBattle* Fight = FleetWar.Get();
			const FFleetGroup* Of = Fight ? Fight->Group(GroupId) : nullptr;
			Page.Title = Of ? FString::Printf(TEXT("Special orders to %s"), *Of->Name) : FString(TEXT("Special orders"));
			Page.Glyph = TEXT("ship");
			Page.Subtitle = TEXT("Each captain tries it: the better the captain, the surer it is carried out. Botched, nothing comes of it for a while.");
			static const TCHAR* Hints[] = {TEXT(""), TEXT("hits do less for twelve seconds; her guns slower"), TEXT("faster for twenty seconds, slower to turn"),
				TEXT("round in half the time for ten seconds, slower"), TEXT("her gunners take their time: straighter shooting for twenty seconds")};
			for (int32 Index = 1; Index < static_cast<int32>(ASpaceWarship::ESpecial::Count); ++Index)
			{
				const ASpaceWarship::ESpecial Which = static_cast<ASpaceWarship::ESpecial>(Index);
				FSpaceMenuRow& Row = Page.Add(ASpaceWarship::SpecialName(Which));
				Row.Glyph = TEXT("ship");
				Row.Hint = Hints[Index];
				Row.Act = [this, GroupId, Which]()
				{
					int32 Done = 0;
					int32 Tried = 0;
					if (FSpaceFleetBattle* Fight = FleetWar.Get())
					{
						if (const FFleetGroup* Of = Fight->Group(GroupId))
						{
							for (const TWeakObjectPtr<ASpaceRaider>& Craft : Of->Members)
							{
								ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
								if (Big && Big->IsAlive() && Big->CanTrySpecial())
								{
									++Tried;
									Done += Big->TrySpecial(Which) ? 1 : 0;
								}
							}
						}
					}
					Announce(Tried == 0 ? FString(TEXT("THEIR CAPTAINS CANNOT YET: AN ORDER IS IN HAND, OR WAS BOTCHED"))
						: FString::Printf(TEXT("%s: CARRIED OUT BY %d OF %d"), *FString(ASpaceWarship::SpecialName(Which)).ToUpper(), Done, Tried));
					MenuStack.Close();
				};
			}
			Page.Add(TEXT("Never mind")).Act = [this]() { MenuStack.Close(); };
		});
	}
	if (Player->WasInputKeyJustPressed(EKeys::F7))
	{
		War.Delegate(FleetSelected, !Selected->bDelegated);
		Announce(Selected->bDelegated ? FString::Printf(TEXT("%s: AS YOU SEE FIT"), *Selected->Name.ToUpper()) : FString::Printf(TEXT("%s: ON MY ORDERS"), *Selected->Name.ToUpper()));
	}
	if (bChanged)
	{
		War.Give(FleetSelected, Orders, Now);
		Announce(FString::Printf(TEXT("TO %s: %s"), *Selected->Name.ToUpper(), *War.Describe(Orders, Selected->bSquadron).ToUpper()));
	}
}

void ASpaceGameMode::DrawFleetMap(const FSpacePaint& Paint, const float W, const float H, TFunctionRef<bool(const FVector&, FVector2D&)> Place) const
{
	using namespace SpaceUi;
	using FP = FSpacePaint;
	if (!FleetWar.IsValid())
	{
		return;
	}
	// Drawn like the rest of the game's pages: plain words, no boxes, colour only where it says something.
	const FMenuLook Look;
	const auto Say = [](const FSpacePaint& On, const FString& Words, const float AtX, const float AtY, const float Size, const FLinearColor& Colour, const FP::EAlign Align = FP::Left)
	{
		return SpaceHudArt::Words(On, Sentence(Words), AtX, AtY - 2.f, Size * 1.36f, Colour, Align, FP::Medium);
	};
	// A line too long for its column ends at a whole word.
	const auto Brief = [](const FString& Words, const int32 Most)
	{
		if (Words.Len() <= Most) { return Words; }
		int32 Cut = INDEX_NONE;
		const FString Start = Words.Left(Most);
		Start.FindLastChar(TEXT(' '), Cut);
		return (Cut > Most / 2 ? Start.Left(Cut) : Start) + TEXT("\u2026");
	};
	// Names on the map keep clear of each other: one that would cover another moves a line down or up.
	TArray<FBox2D> Taken;
	const auto Name = [&Taken, &Say](const FSpacePaint& On, const FString& Words, const float AtX, const float AtY, const float Size, const FLinearColor& Colour, const FP::EAlign Align = FP::Left)
	{
		const float Wide = On.Measure(Sentence(Words), Size * 1.36f, FP::Medium);
		const float High = Size * 1.6f;
		const float Left = Align == FP::Centre ? AtX - Wide * 0.5f : AtX;
		FBox2D Best(FVector2D(Left, AtY), FVector2D(Left + Wide, AtY + High));
		for (const int32 Lines : {0, 1, -1, 2, -2, 3, -3, 4, -4})
		{
			const FBox2D Here(FVector2D(Left, AtY + Lines * High), FVector2D(Left + Wide, AtY + (Lines + 1) * High));
			if (!Taken.ContainsByPredicate([&Here](const FBox2D& Other) { return Other.Intersect(Here); }))
			{
				Best = Here;
				break;
			}
		}
		Taken.Add(Best.ExpandBy(-1.0));
		Say(On, Words, AtX, static_cast<float>(Best.Min.Y), Size, Colour, Align);
	};
	const FSpaceFleetBattle& War = *FleetWar;
	const FVector Up = War.Up;
	const int32 FoeSide = War.PlayerSide == 1 ? 0 : 1;
	// The sunlit world below is a backdrop here: dimmed, so that marks and names read over white cloud too.
	Paint.Rect(0.f, 0.f, W, H, Fade(Deeper, 0.62f));
	// Names stay off the ships' marks as well.
	for (const FFleetGroup& Each : War.Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			FVector2D At;
			if (Craft.IsValid() && Craft->IsAlive() && FleetSees(Craft->GetActorLocation(), Each.Side) && Place(Craft->GetActorLocation(), At))
			{
				const double Half = Craft->IsCapital() ? 11.0 : 5.0;
				Taken.Add(FBox2D(At - FVector2D(Half, Half), At + FVector2D(Half, Half + (Craft->IsCapital() ? 10.0 : 0.0))));
			}
		}
	}
	// --- the battle's plane, as a faint grid about where the camera looks ---
	{
		const double Span = CommandView.Distance * 0.9;
		double Step = 100000.0;
		for (const double Nice : {100000.0, 200000.0, 500000.0, 1000000.0, 2000000.0, 5000000.0})
		{
			Step = Span / Nice > 6.0 ? Nice : Step;
		}
		const FVector Flat = CommandView.Ahead0;
		const FVector Across = CommandView.Right0;
		const FVector Middle = CommandView.Focus - Flat * FMath::Fmod(FVector::DotProduct(CommandView.Focus, Flat), Step) - Across * FMath::Fmod(FVector::DotProduct(CommandView.Focus, Across), Step);
		const int32 Lines = FMath::Clamp(FMath::CeilToInt32(Span / Step), 2, 6);
		for (int32 Index = -Lines; Index <= Lines; ++Index)
		{
			for (const bool bAlong : {true, false})
			{
				const FVector A = Middle + (bAlong ? Across : Flat) * Index * Step - (bAlong ? Flat : Across) * Lines * Step;
				const FVector B = Middle + (bAlong ? Across : Flat) * Index * Step + (bAlong ? Flat : Across) * Lines * Step;
				// (Drawn in pieces, so that the parts behind the camera are left out.)
				for (int32 Piece = 0; Piece < 8; ++Piece)
				{
					FVector2D P;
					FVector2D Q;
					if (Place(FMath::Lerp(A, B, Piece / 8.0), P) && Place(FMath::Lerp(A, B, (Piece + 1) / 8.0), Q))
					{
						SpaceFleetView::Faint(Paint, P, Q, Fade(Glass, (Index == 0 ? 0.22f : 0.1f) * (1.f - FMath::Abs(Piece - 3.5f) / 5.f)), 1.f);
					}
				}
			}
		}
	}
	// --- the selected group's orders, under the ships ---
	if (const FFleetGroup* Picked = War.Group(FleetSelected))
	{
		FVector2D From;
		if (Place(Picked->Anchor, From))
		{
			if (Picked->Target.IsValid() && FleetSees(Picked->Target->GetActorLocation(), FoeSide))
			{
				FVector2D To;
				if (Place(Picked->Target->GetActorLocation(), To))
				{
					Paint.Line(From, To, Fade(Red, 0.75f), 2.f);
				}
			}
			if (Picked->Acting.Move == EFleetMove::ToPoint && !Picked->bSquadron)
			{
				FVector2D To;
				if (Place(Picked->Acting.Point, To))
				{
					Paint.Line(From, To, Fade(Amber, 0.8f), 1.5f);
					// A ring on the plane where it is to be.
					const FVector Flat = CommandView.Ahead0;
					const FVector Across = CommandView.Right0;
					for (int32 Piece = 0; Piece < 24; ++Piece)
					{
						const double A0 = Piece * UE_TWO_PI / 24.0;
						const double A1 = (Piece + 1) * UE_TWO_PI / 24.0;
						FVector2D P;
						FVector2D Q;
						if (Place(Picked->Acting.Point + (Flat * FMath::Cos(A0) + Across * FMath::Sin(A0)) * 60000.0, P) && Place(Picked->Acting.Point + (Flat * FMath::Cos(A1) + Across * FMath::Sin(A1)) * 60000.0, Q))
						{
							Paint.Line(P, Q, Amber, 1.5f);
						}
					}
				}
			}
		}
		// Each ship's place in the formation, as a small mark.
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Picked->Members)
		{
			FVector2D Slot;
			if (Craft.IsValid() && Craft->IsAlive() && Craft->IsCapital() && Place(Craft->Command.StationCm, Slot))
			{
				Paint.Arc(Slot.X, Slot.Y, 4.f, Fade(Amber, 0.6f), 1.f);
			}
		}
	}
	// --- the ships ---
	int32 Number = 0;
	TMap<int32, int32> Numbers;
	for (const FFleetGroup& Each : War.Groups)
	{
		if (War.CanOrder(Each.Id))
		{
			Numbers.Add(Each.Id, ++Number);
		}
	}
	const auto Plane = [this, &Up](const FVector& At) { return At - Up * FVector::DotProduct(At - CommandView.Focus, Up); };
	for (const FFleetGroup& Each : War.Groups)
	{
		const bool bOurs = Each.Side == War.PlayerSide;
		const bool bPicked = Each.Id == FleetSelected;
		const FLinearColor Colour = bOurs ? (Each.bPlayers ? Green : Glass) : Red;
		FVector2D Sum = FVector2D::ZeroVector;
		float Top = 1.0e9f;
		int32 Shown = 0;
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			FVector2D At;
			if (!Craft.IsValid() || !Craft->IsAlive() || !FleetSees(Craft->GetActorLocation(), Each.Side) || !Place(Craft->GetActorLocation(), At))
			{
				continue;
			}
			Sum += At;
			Top = FMath::Min(Top, At.Y);
			++Shown;
			// A stalk down (or up) to the battle's plane: how high or low it is.
			FVector2D Foot;
			if (Place(Plane(Craft->GetActorLocation()), Foot))
			{
				SpaceFleetView::Faint(Paint, At, Foot, Fade(Colour, 0.35f), 1.f);
				SpaceFleetView::Faint(Paint, FVector2D(Foot.X - 3.f, Foot.Y), FVector2D(Foot.X + 3.f, Foot.Y), Fade(Colour, 0.5f), 1.5f);
			}
			if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get()))
			{
				// A bracket as big as she looks (never smaller than a mark), her name when near, her hull and shields.
				FVector2D Bow;
				FVector2D Stern;
				float Size = 12.f;
				if (Place(Big->GetActorLocation() + Big->GetActorForwardVector() * Big->LengthM() * 50.0, Bow) && Place(Big->GetActorLocation() - Big->GetActorForwardVector() * Big->LengthM() * 50.0, Stern))
				{
					Size = FMath::Clamp(static_cast<float>(FVector2D::Distance(Bow, Stern)) * 0.6f, 9.f, 120.f);
				}
				const FLinearColor Edge = Big->IsDisabled() ? Amber : bPicked ? Amber : Colour;
				for (const float SX : {-1.f, 1.f})
				{
					for (const float SY : {-1.f, 1.f})
					{
						Paint.Line(At.X + SX * Size, At.Y + SY * Size, At.X + SX * Size * 0.55f, At.Y + SY * Size, Edge, bPicked ? 2.f : 1.5f);
						Paint.Line(At.X + SX * Size, At.Y + SY * Size, At.X + SX * Size, At.Y + SY * Size * 0.55f, Edge, bPicked ? 2.f : 1.5f);
					}
				}
				Paint.Rect(At.X - Size, At.Y + Size + 4.f, 2.f * Size * static_cast<float>(Big->ShieldShare()), 2.f, Glass);
				Paint.Rect(At.X - Size, At.Y + Size + 8.f, 2.f * Size * static_cast<float>(Big->HullShare()), 2.f, Health(Big->HullShare()));
				if (Size > 22.f || bPicked)
				{
					Name(Paint, Big->Title(), At.X + Size + 6.f, At.Y - Size, 10.f, Fade(Edge, 0.9f));
				}
				if (Big->IsBeingBoarded())
				{
					Name(Paint, FString::Printf(TEXT("Boarded, %s"), *Big->BoardingState()), At.X + Size + 6.f, At.Y - Size + 14.f, 10.f, Amber);
				}
				if (Big->SpecialNow() != ASpaceWarship::ESpecial::None && (Size > 22.f || bPicked))
				{
					Name(Paint, FString::Printf(TEXT("%s, %.0f s"), *FString(ASpaceWarship::SpecialName(Big->SpecialNow())), Big->SpecialSecondsLeft()), At.X + Size + 6.f,
						At.Y - Size + 28.f, 10.f, Fade(Edge, 0.8f));
				}
				else if (Big->IsDisabled())
				{
					Name(Paint, TEXT("Disabled"), At.X + Size + 6.f, At.Y - Size + 14.f, 10.f, Amber);
				}
			}
			else
			{
				// A fighter: a small diamond.
				const float D = bPicked ? 5.f : 3.5f;
				Paint.Line(At.X, At.Y - D, At.X + D, At.Y, Colour, 1.2f);
				Paint.Line(At.X + D, At.Y, At.X, At.Y + D, Colour, 1.2f);
				Paint.Line(At.X, At.Y + D, At.X - D, At.Y, Colour, 1.2f);
				Paint.Line(At.X - D, At.Y, At.X, At.Y - D, Colour, 1.2f);
			}
		}
		if (Shown == 0)
		{
			continue;
		}
		const FVector2D Mid = Sum / Shown;
		const int32* Key = Numbers.Find(Each.Id);
		const FString Called = Key ? FString::Printf(TEXT("%d  %s"), *Key, *Each.Name) : Each.Name;
		Name(Paint, Called, Mid.X, Top - 30.f, 12.f, bPicked ? Amber : Fade(Colour, 0.95f), FP::Centre);
		if (bOurs && !(Each.Ordered == Each.Acting))
		{
			Name(Paint, TEXT("Orders on their way"), Mid.X, Top - 46.f, 10.f, Amber, FP::Centre);
		}
	}
	// The player's own ship.
	if (Ship)
	{
		FVector2D At;
		if (Place(Ship->GetActorLocation(), At))
		{
			Paint.Arc(At.X, At.Y, 9.f, Green, 2.f);
			Name(Paint, TEXT("You"), At.X + 12.f, At.Y - 6.f, 11.f, Green);
		}
	}
	// --- the top bar: the battle, the strengths, the player's post and their orders ---
	Gradient(Paint, 0.f, 0.f, W, 86.f, Fade(Deeper, 0.85f), Fade(Deeper, 0.f));
	const FFleetSide* Mine = War.Sides.IsValidIndex(War.PlayerSide) ? &War.Sides[War.PlayerSide] : nullptr;
	const FFleetSide* Foe = War.Sides.IsValidIndex(FoeSide) ? &War.Sides[FoeSide] : nullptr;
	Paint.Text(TEXT("Command"), 30.f, 18.f, 34.f, Ink, FP::Left, FP::Light);
	if (Mine && Foe)
	{
		const double Ours = War.Power(War.PlayerSide);
		const double Theirs = War.Power(FoeSide);
		const double Total = FMath::Max(Ours + Theirs, 1.0);
		Paint.Text(FString::Printf(TEXT("%s  against  %s"), *Mine->Name, *Foe->Name), 210.f, 20.f, 20.f, Ink, FP::Left, FP::Medium);
		SpaceHudArt::Round(Paint, 210.f, 52.f, 400.f * static_cast<float>(Ours / Total) - 2.f, 4.f, 2.f, Glass);
		SpaceHudArt::Round(Paint, 212.f + 400.f * static_cast<float>(Ours / Total), 52.f, 400.f * static_cast<float>(Theirs / Total) - 2.f, 4.f, 2.f, Red);
		Say(Paint, FString::Printf(TEXT("Your post: %s"), FSpaceFleetBattle::PostName(War.PlayerPost)), 650.f, 24.f, 12.f, Amber);
		if (!War.OrdersForPlayer.IsEmpty())
		{
			Say(Paint, FString::Printf(TEXT("Orders: %s"), *War.OrdersForPlayer), 650.f, 44.f, 12.f, Ink);
		}
		if (CommandView.bSlow)
		{
			Say(Paint, TEXT("Time slowed"), W - SpaceFleetView::PanelW - 30.f, 24.f, 13.f, Amber, FP::Right);
		}
		if (War.bOver)
		{
			Paint.Text(War.Winner == War.PlayerSide ? TEXT("Victory") : TEXT("Defeat"), W - SpaceFleetView::PanelW - 30.f, 40.f, 28.f, War.Winner == War.PlayerSide ? Green : Red, FP::Right, FP::Medium);
		}
	}
	// --- the panel: the order of battle, the selected group's orders, the enemy as seen, what has happened ---
	const float PanelX = W - SpaceFleetView::PanelW;
	// Dark all the way behind the words: sunlit cloud is white, and so are they.
	Gradient(Paint, PanelX - 90.f, 0.f, 80.f, H, Fade(Deeper, 0.f), Fade(Deeper, 0.88f), true);
	Paint.Rect(PanelX - 10.f, 0.f, SpaceFleetView::PanelW + 10.f, H, Fade(Deeper, 0.88f));
	Gradient(Paint, 0.f, H - 80.f, PanelX - 10.f, 80.f, Fade(Deeper, 0.f), Fade(Deeper, 0.85f));
	float Y = 96.f;
	const float X = PanelX + 10.f;
	const float RowW = SpaceFleetView::PanelW - 40.f;
	Say(Paint, TEXT("Your side"), X, Y, 12.f, GlassDim);
	Y += 20.f;
	if (Mine)
	{
		Paint.Text(Mine->Captain.bPlayer ? FString(TEXT("You command the fleet")) : FString::Printf(TEXT("%s %s commands the fleet"), *Mine->Captain.Rank, *Mine->Captain.Name), X, Y, 17.f, Ink, FP::Left, FP::Medium);
		Y += 24.f;
	}
	const auto Grade = [](const int32 Skill) { return FString(Skill > 2 ? TEXT("veteran") : Skill == 2 ? TEXT("seasoned") : Skill == 1 ? TEXT("trained") : TEXT("green")); };
	for (const FFleetGroup& Each : War.Groups)
	{
		if (Each.Side != War.PlayerSide)
		{
			continue;
		}
		const bool bPicked = Each.Id == FleetSelected;
		// (The player's own ship counted in her group.)
		const int32 Left = War.Present(Each);
		const int32 Whole = Each.Size + (Each.bPlayers ? 1 : 0);
		if (bPicked)
		{
			SpaceHudArt::Round(Paint, X - 10.f, Y - 5.f, RowW + 20.f, 66.f, 8.f, Fade(Ink, 0.1f));
			SpaceHudArt::Round(Paint, X - 10.f, Y + 5.f, 3.f, 46.f, 1.5f, Ink);
		}
		const int32* Key = Numbers.Find(Each.Id);
		Paint.Text(FString::Printf(TEXT("%s%s"), Key ? *FString::Printf(TEXT("%d  "), *Key) : TEXT("    "), *Each.Name), X, Y, 19.f, Each.bPlayers ? Green : Ink, FP::Left, FP::Medium);
		Paint.Text(FString::Printf(TEXT("%d of %d %s"), Left, FMath::Max(Whole, Left), Each.bSquadron ? TEXT("fighters") : TEXT("ships")), X + RowW, Y + 1.f, 17.f, Left > 0 ? Ink : Red, FP::Right, FP::Medium);
		Say(Paint, (Each.Leader.bPlayer ? FString(TEXT("Led by you")) : FString::Printf(TEXT("%s %s, %s"), *Each.Leader.Rank, *Each.Leader.Name, *Grade(Each.Leader.Skill)))
			+ (Each.bDelegated ? TEXT(", as they see fit") : TEXT("")), X + 24.f, Y + 24.f, 10.6f, InkDim);
		Say(Paint, Brief(Each.Doing, 58), X + 24.f, Y + 42.f, 10.6f, bPicked ? Amber : Fade(Glass, 0.8f));
		if (!Each.bPlayers && Left > 0)
		{
			// Its nerve.
			const bool bLow = Each.bBroken || Each.IsShaken();
			Say(Paint, FString::Printf(TEXT("%s %d"), FSpaceFleetBattle::NerveOf(Each), FMath::RoundToInt(FMath::Max(Each.Morale, 0.0))), X + RowW, Y + 24.f, 10.6f,
				Each.bBroken ? Red : bLow ? Amber : InkDim, FP::Right);
		}
		Y += 68.f;
		if (Y > 600.f)
		{
			break;
		}
	}
	Y += 4.f;
	Say(Paint, TEXT("The enemy, as seen"), X, Y, 12.f, Fade(Red, 0.8f));
	Y += 20.f;
	for (const FFleetGroup& Each : War.Groups)
	{
		if (Each.Side == War.PlayerSide)
		{
			continue;
		}
		int32 Seen = 0;
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			Seen += Craft.IsValid() && Craft->IsAlive() && FleetSees(Craft->GetActorLocation(), Each.Side) ? 1 : 0;
		}
		const bool bGone = War.Alive(Each) == 0 && !(Each.bSquadron && Each.Carrier.IsValid() && Each.Carrier->IsAlive());
		Paint.Text(Each.Name, X + 24.f, Y, 17.f, Seen > 0 ? Ink : InkDim, FP::Left, FP::Medium);
		Paint.Text(bGone ? FString(TEXT("gone")) : Seen > 0 ? FString::Printf(TEXT("%d seen"), Seen) : FString(TEXT("not seen")), X + RowW, Y, 16.f, Seen > 0 ? Red : InkDim, FP::Right, FP::Medium);
		Y += 24.f;
		if (Y > 790.f)
		{
			break;
		}
	}
	// Help on its way, by jump.
	if (WorldInbound.Num() > 0)
	{
		Y += 6.f;
		Say(Paint, TEXT("Coming by jump"), X, Y, 12.f, GlassDim);
		Y += 20.f;
	}
	for (const FWorldInbound& Coming : WorldInbound)
	{
		const FSpaceFleet* Fleet = Sim.Fleet(Coming.Fleet);
		if (!Fleet || Y > 800.f)
		{
			continue;
		}
		const bool bMine = Coming.Side == War.PlayerSide;
		Paint.Text(FString::Printf(TEXT("%s, for the %s"), *Fleet->Name, *War.Sides[FMath::Clamp(Coming.Side, 0, War.Sides.Num() - 1)].Name), X + 24.f, Y, 16.f, bMine ? Green : Red);
		Paint.Text(FString::Printf(TEXT("%.0f s"), FMath::Max(Coming.At - GetWorld()->GetTimeSeconds(), 0.0)), X + RowW, Y, 16.f, bMine ? Green : Red, FP::Right, FP::Medium);
		Y += 22.f;
	}
	Y = FMath::Max(Y + 10.f, 820.f);
	Say(Paint, TEXT("What has happened"), X, Y, 11.f, GlassDim);
	Y += 22.f;
	for (int32 Index = FMath::Max(War.Log.Num() - 5, 0); Index < War.Log.Num(); ++Index)
	{
		Say(Paint, Brief(War.Log[Index], 62), X, Y, 10.6f, Ink);
		Y += 21.f;
	}
	// The keys.
	float KeyX = 24.f;
	float KeyY = H - 62.f;
	for (const TPair<const TCHAR*, const TCHAR*>& Each : TArray<TPair<const TCHAR*, const TCHAR*>>{{TEXT("Click"), TEXT("group")}, {TEXT("RMB"), TEXT("attack / go")}, {TEXT("1-9"), TEXT("group")},
		{TEXT("F1"), TEXT("move")}, {TEXT("F2"), TEXT("formation")}, {TEXT("F3"), TEXT("stance")}, {TEXT("F4"), TEXT("target")}, {TEXT("F5"), TEXT("fighters")}, {TEXT("F6"), TEXT("board")},
		{TEXT("F7"), TEXT("their call")}, {TEXT("F8"), TEXT("retreat")}, {TEXT("F9"), TEXT("special")}, {TEXT("F10"), TEXT("troops down")}, {TEXT("F11"), TEXT("rally")}, {TEXT("WASD QE"), TEXT("camera")}, {TEXT("P"), TEXT("slow time")}, {TEXT("U"), TEXT("back")}})
	{
		// Two rows, short of the panel.
		if (KeyX > PanelX - 170.f)
		{
			KeyX = 24.f;
			KeyY += 30.f;
		}
		KeyX += Key(Paint, Each.Key, Each.Value, KeyX, KeyY, 0.8f) + 12.f;
	}
}
