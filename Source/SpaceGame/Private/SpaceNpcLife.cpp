// What the people of a place do with their day when nobody is shooting: each keeps hours of
// their own by the game's clock. Those who keep a counter keep it, with a meal away from it;
// the watch walk their round; hands work, look over whatever lands, and go home at night;
// travellers sit, browse, stroll, come and go. Anyone at a loose end may stop for a word with
// someone near, and those words are heard by a player who is close enough.
//
// They get about by the place's own walks (ASpaceSite::Route); spots are used by one at a time.

#include "SpaceDailyLife.h"
#include "SpaceCarryLife.h"
#include "SpaceDailyStreet.h"
#include "SpaceSite.h"
#include "SpaceQuarterPatrons.h"
#include "SpaceQuarterWalks.h"
#include "SpaceBodySteps.h"
#include "SpaceBenchWorld.h"
#include "SpaceTernHouse.h"
#include "SpaceRainHouse.h"
#include "SpaceArcades.h"
#include "SpaceStreetLife.h"
#include "SpaceStreetcar.h"
#include "SpaceStreetRhythm.h"
#include "SpaceStreetPassing.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceMetaHuman.h"
#include "SpaceSpokenFaces.h"
#include "SpaceNpcLivingDirector.h"
#include "SpaceShip.h"
#include "SpaceWyvernFitter.h"

namespace SpaceNpcSystemsBridge
{
	void ReleaseDivisionCoverForNpc(const ASpaceNpc* Npc, bool bRemoveState);
	void NotifyGunfireThreat(const UWorld* World, const FVector& ThreatWorldCm, float AlertRadiusM, float Severity01);
	void UnregisterLivingNpc(const UWorld* World, int32 NpcId);
	bool ApplyLivingDirectorToAnimBridge(const UWorld* World, int32 NpcId, FSpaceNpcAnimBridgeState& InOutBridge);
	bool QueryAndTickLivingAlert(const UWorld* World, double LocalSolarHour, int32 NpcId, FSpaceCivilianAlertRecord& OutAlert);
}

namespace
{
	constexpr double HourSeconds = FSpaceEconomy::DaySeconds / 24.0;

	bool IsNpcLivingShowcaseActive()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("PlanetNpcLivingShowcase"));
	}

	bool Keeps(const FString& Role)
	{
		return Role == TEXT("trader") || Role == TEXT("farmer") || Role == TEXT("dock_master") || Role == TEXT("mechanic")
			|| Role == TEXT("bartender") || Role == TEXT("leader") || Role == TEXT("water_merchant");
	}

	bool IsDrinkServer(const FString& Role)
	{
		return Role == TEXT("bartender") || Role == TEXT("barkeep") || Role == TEXT("barista");
	}

	// The fitted orbital ports, Concord and medina have assigned counter staff.
	// Off-shift residents, strollers and unstaffed fixtures keep their usual
	// schedules. A mechanic on the promenade need not be a shop mechanic.
	bool ServicePost(const ASpaceSite* Site, int32 Spot, const FString& Role)
	{
		if (!Site || !Site->PeopleSpots().IsValidIndex(Spot)) { return false; }
		const FString& Pose = Site->PeopleSpots()[Spot].Pose;
		if (Pose == TEXT("serve") || Pose == TEXT("serve_side")) { return true; }
		if (!Site->RimShuttle()) { return Site->HasConcordPost(Spot); }
		if (Role == TEXT("merchant"))
		{
			FVector Point, Face;
			return Site->PlayerSpot(FString::Printf(TEXT("orbit_queue_%02d_0"), Spot), Point, Face);
		}
		return Keeps(Role) || Role == TEXT("barkeep") || Role == TEXT("medbay_medic") || Role == TEXT("scientist");
	}

	bool IsWatchRole(const FString& Role)
	{
		return Role == TEXT("guard") || Role == TEXT("gate_guard") || Role == TEXT("smuggler_lookout");
	}

	bool IsWorkerRole(const FString& Role)
	{
		return Role == TEXT("worker") || Role == TEXT("scrapper");
	}

	bool IsCounterRole(const FString& Role)
	{
		return Role == TEXT("trader") || Role == TEXT("bartender") || Role == TEXT("farmer") || Role == TEXT("water_merchant");
	}

	uint32 BuildSlotKindMask(const TArray<FName>& PreferredKinds)
	{
		uint32 KindMask = ESpaceSmartSlotKind::None;
		for (const FName KindFName : PreferredKinds)
		{
			KindMask |= FSpaceSmartObjectRegistry::SlotKindFromString(KindFName.ToString());
		}
		return KindMask;
	}

	int32 AllocateSmartClaimantId()
	{
		static int32 GNextClaimantId = 100000;
		const int32 AssignedId = GNextClaimantId++;
		if (GNextClaimantId <= 0)
		{
			GNextClaimantId = 100000;
		}
		return AssignedId;
	}

	ESpaceLivingDutyRole ClassifyLivingDutyRole(const FString& InRoleKey, const bool bInShipCrew, const int32 InCrewTrade)
	{
		if (bInShipCrew)
		{
			switch (static_cast<FSpaceCrew::ERole>(InCrewTrade))
			{
			case FSpaceCrew::ERole::Pilot:
				return ESpaceLivingDutyRole::ShipPilot;
			case FSpaceCrew::ERole::Gunner:
			case FSpaceCrew::ERole::Navigator:
				return ESpaceLivingDutyRole::ShipCopilotWeapons;
			case FSpaceCrew::ERole::Engineer:
				return ESpaceLivingDutyRole::ShipFlightEngineer;
			case FSpaceCrew::ERole::Quartermaster:
				return ESpaceLivingDutyRole::ShipCargoLoader;
			case FSpaceCrew::ERole::Security:
				return ESpaceLivingDutyRole::SecurityPatrol;
			default:
				return ESpaceLivingDutyRole::ShipOffDutyCrew;
			}
		}
		if (IsCounterRole(InRoleKey) || InRoleKey == TEXT("merchant") || InRoleKey == TEXT("barkeep"))
		{
			return ESpaceLivingDutyRole::Vendor;
		}
		if (IsWatchRole(InRoleKey))
		{
			return ESpaceLivingDutyRole::SecurityPatrol;
		}
		if (InRoleKey == TEXT("mechanic") || InRoleKey == TEXT("dock_master") || IsWorkerRole(InRoleKey))
		{
			return ESpaceLivingDutyRole::HangarMechanic;
		}
		if (InRoleKey == TEXT("traveller") || InRoleKey == TEXT("patron"))
		{
			return ESpaceLivingDutyRole::Customer;
		}
		return ESpaceLivingDutyRole::Civilian;
	}

	ESpaceShipCrewDuty ClassifyShipCrewDuty(const int32 InCrewTrade)
	{
		switch (static_cast<FSpaceCrew::ERole>(InCrewTrade))
		{
		case FSpaceCrew::ERole::Pilot:
			return ESpaceShipCrewDuty::Pilot;
		case FSpaceCrew::ERole::Gunner:
		case FSpaceCrew::ERole::Navigator:
			return ESpaceShipCrewDuty::CopilotWeapons;
		case FSpaceCrew::ERole::Engineer:
			return ESpaceShipCrewDuty::FlightEngineer;
		case FSpaceCrew::ERole::Quartermaster:
			return ESpaceShipCrewDuty::CargoDeckLoader;
		default:
			return ESpaceShipCrewDuty::PreflightDeckCheck;
		}
	}

	struct FLivingWorldDirectorState
	{
		TWeakObjectPtr<const UWorld> OwnerWorld;
		FSpaceNpcLivingDirector Director;
		uint64 LastTickedFrame = MAX_uint64;
		double LastTickWorldTimeSec = -1.0;
		double NextAutoPairWorldTimeSec = 0.0;
		TSet<int32> RegisteredNpcIds;
		TSet<FName> SeededSiteNames;
	};

	FLivingWorldDirectorState& GetLivingDirectorState(const UWorld* World)
	{
		static FLivingWorldDirectorState State;
		if (World != nullptr && State.OwnerWorld.Get() != World)
		{
			State.Director.Reset();
			State.OwnerWorld = World;
			State.LastTickedFrame = MAX_uint64;
			State.LastTickWorldTimeSec = -1.0;
			State.NextAutoPairWorldTimeSec = 0.0;
			State.RegisteredNpcIds.Reset();
			State.SeededSiteNames.Reset();
		}
		return State;
	}

	void TickLivingDirectorForFrame(FLivingWorldDirectorState& State, const UWorld* World, const double LocalSolarHour)
	{
		if (World == nullptr || State.LastTickedFrame == GFrameCounter)
		{
			return;
		}
		const double NowSec = World->GetTimeSeconds();
		const double DeltaSec = (State.LastTickWorldTimeSec >= 0.0)
			? FMath::Clamp(NowSec - State.LastTickWorldTimeSec, 0.0, 0.25)
			: 0.016;
		State.LastTickedFrame = GFrameCounter;
		State.LastTickWorldTimeSec = NowSec;

		State.Director.Tick(static_cast<float>(DeltaSec), LocalSolarHour);
		if (NowSec >= State.NextAutoPairWorldTimeSec)
		{
			State.Director.AutoPairSocialConversations();
			State.Director.AutoPairVendorCustomerLoops();
			State.NextAutoPairWorldTimeSec = NowSec + 1.5;
		}
	}

	void SeedSiteAnchorsIntoLivingDirector(FLivingWorldDirectorState& State, ASpaceSite* InSite, const FVector& InUp)
	{
		if (InSite == nullptr)
		{
			return;
		}
		const FName SiteKey(*InSite->SiteName());
		if (SiteKey == NAME_None || State.SeededSiteNames.Contains(SiteKey))
		{
			return;
		}
		State.SeededSiteNames.Add(SiteKey);

		const FVector GateLocCm = InSite->Gate();
		State.Director.RegisterSafeZone(FName(TEXT("site_gate")), GateLocCm, 450.0f);
		if (!InSite->NavNodes().IsEmpty())
		{
			for (uint32 SeedIdx = 0u; SeedIdx < 3u; ++SeedIdx)
			{
				const FVector RefugePt = InSite->Refuge(GateLocCm, 97u + SeedIdx * 31u);
				State.Director.RegisterSafeZone(
					FName(*FString::Printf(TEXT("site_refuge_%u"), SeedIdx)),
					RefugePt,
					420.0f);
			}
		}

		int32 CoverCount = 0;
		for (const ASpaceSite::FSpot& SpotRec : InSite->PeopleSpots())
		{
			if (CoverCount >= 24)
			{
				break;
			}
			const bool bCoverLikeSpot = SpotRec.Pose.Equals(TEXT("sit"), ESearchCase::IgnoreCase)
				|| SpotRec.Pose.Equals(TEXT("lean"), ESearchCase::IgnoreCase)
				|| IsCounterRole(SpotRec.Role);
			if (!bCoverLikeSpot)
			{
				continue;
			}
			const FVector FlatFace = (SpotRec.Facing - InUp * FVector::DotProduct(SpotRec.Facing, InUp))
				.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FName AnchorKind = IsCounterRole(SpotRec.Role)
				? SpaceNpcSlotIds::StandVendorCounter()
				: SpaceNpcSlotIds::SitPlazaBench();
			State.Director.RegisterCoverAnchor(SpotRec.AtCm, FlatFace, AnchorKind, /*bInLowCoverCrouch=*/true);
			++CoverCount;
		}
	}

	void SyncShipCrewRosterInLivingDirector(
		FLivingWorldDirectorState& State,
		ASpaceGameMode* InGame,
		ASpaceSite* InSite,
		const int32 InNpcId,
		const FString& InCallsign,
		const bool bIsShipCrew,
		const int32 InCrewTrade,
		FName& OutShipId)
	{
		OutShipId = NAME_None;
		ASpaceShip* ActiveShip = InGame ? InGame->PlayerShip() : nullptr;
		if (ActiveShip == nullptr)
		{
			return;
		}
		const FString ShipClassId = ActiveShip->Class().Id;
		if (ShipClassId.IsEmpty())
		{
			return;
		}
		const FName ShipKey(*ShipClassId);
		FSpaceShipCrewRoster* RosterPtr = State.Director.FindShipRoster(ShipKey);
		if (RosterPtr == nullptr)
		{
			const FName SiteNameKey = InSite ? FName(*InSite->SiteName()) : NAME_None;
			FSpaceShipCrewRoster NewRoster(ShipKey, SiteNameKey, ActiveShip->GetActorTransform());
			NewRoster.PopulateCanonicalV7Layout(ShipKey);
			RosterPtr = &State.Director.RegisterShipRoster(NewRoster);
		}
		RosterPtr->SetShipWorldTransformCm(ActiveShip->GetActorTransform());
		RosterPtr->SetOperationalMode(ActiveShip->IsLanded()
			? ESpaceShipOperationalMode::DockedAtPad
			: ESpaceShipOperationalMode::InFlightCruise);
		RosterPtr->SetPlayerAtHelm(ActiveShip->HasPilot());

		if (bIsShipCrew && InNpcId > 0)
		{
			OutShipId = ShipKey;
			if (RosterPtr->FindCrewMember(InNpcId) == nullptr)
			{
				RosterPtr->AddCrewMember(
					InNpcId,
					FName(*InCallsign),
					ClassifyShipCrewDuty(InCrewTrade));
			}
		}
	}

	/**
	 * Lightweight ambient world stimulus check feeding the global NotifyCivilianHazardPulse() hook
	 * whenever the player fires a weapon nearby or lands/hovers a starship low over a port pad.
	 */
	void DetectAmbientGunfireAndShipWash(
		ASpaceGameMode* InGame,
		const APawn* InPlayerPawn,
		const FVector& InNpcLocationCm,
		const FVector& InSafeUp,
		double InWorldTimeSec,
		FSpaceCivilianMicroBehaviorDirector& InBehaviorDir)
	{
		if (const ASpaceCharacter* PlayerChar = Cast<ASpaceCharacter>(InPlayerPawn))
		{
			static TWeakObjectPtr<const ASpaceCharacter> GTrackedShooter;
			static int32 GLastShotsFired = 0;
			if (GTrackedShooter.Get() != PlayerChar)
			{
				GTrackedShooter = PlayerChar;
				GLastShotsFired = PlayerChar->ShotsFired;
			}
			else if (PlayerChar->ShotsFired > GLastShotsFired)
			{
				GLastShotsFired = PlayerChar->ShotsFired;
				NotifyCivilianHazardPulse(
					PlayerChar->GetActorLocation(),
					FSpaceCivilianMicroBehaviorDirector::DefaultGunfireReactionRadiusCm,
					/*bIsGunfire=*/true);
				SpaceNpcSystemsBridge::NotifyGunfireThreat(
					PlayerChar->GetWorld(),
					PlayerChar->GetActorLocation(),
					FSpaceNpcLivingDirector::DefaultGunfireAlertRadiusM,
					1.0f);
			}
			else if (PlayerChar->ShotsFired < GLastShotsFired)
			{
				GLastShotsFired = PlayerChar->ShotsFired;
			}
		}

		const ASpaceShip* ActiveShip = InGame ? InGame->PlayerShip() : nullptr;
		if (ActiveShip != nullptr && !ActiveShip->IsLanded())
		{
			const double AltM = ActiveShip->AltitudeM();
			if (AltM >= 0.0 && AltM < 26.0)
			{
				const FVector WashOriginCm = ActiveShip->GetActorLocation() - InSafeUp * (AltM * 100.0);
				const double MaxWashRadSq = FMath::Square(static_cast<double>(FSpaceCivilianMicroBehaviorDirector::DefaultShipWashReactionRadiusCm));
				if (FVector::DistSquared(WashOriginCm, InNpcLocationCm) <= MaxWashRadSq)
				{
					InBehaviorDir.NotifyHazardPulseIfStale(
						WashOriginCm,
						FSpaceCivilianMicroBehaviorDirector::DefaultShipWashReactionRadiusCm,
						/*bInIsGunfire=*/false,
						InWorldTimeSec,
						1.0);
				}
			}
		}
	}

	// What two people with a minute to spare say to one another: one, then the other.
	const TCHAR* Exchanges[][2] = {
		{TEXT("You hear the Kites took another hauler off the Shoals?"), TEXT("Third this month. The Concord counts them and does nothing.")},
		{TEXT("Fuel is up again at Highport."), TEXT("Everything is up at Highport.")},
		{TEXT("My cousin signed on with the Ringers. Says the rings never stop singing."), TEXT("Give it a year. They all go quiet out there.")},
		{TEXT("That ship on the pad. New paint, old engines."), TEXT("Old engines get you home. It is the new ones that surprise you.")},
		{TEXT("The Combine wants the whole south field for a warehouse."), TEXT("The Combine wants the whole south everything.")},
		{TEXT("They say the Guild has put its ore price up again."), TEXT("Then the Combine will put the price of everything else up to match.")},
		{TEXT("Did you eat yet?"), TEXT("Not since the morning shift. Save me a seat.")},
		{TEXT("Patrol came through at dawn. Two ships, low and slow."), TEXT("Looking, or wanting to be seen looking?")},
		{TEXT("I am thinking of going up to Meridian. See the towers for once."), TEXT("See them from the pad and come home. That is my advice.")},
		{TEXT("Pump four is making that noise again."), TEXT("Pump four has made that noise since before you were born.")},
		{TEXT("Somebody ought to do something about that camp out past the ridge."), TEXT("Somebody with a ship and a gun, and no sense. Not me.")},
		{TEXT("Long shift?"), TEXT("They are all long. This one is just slow as well.")},
		{TEXT("You ever been out to Pale?"), TEXT("Once. Dust, survey markers, and a silence you can hear.")},
		{TEXT("New face on the pad today."), TEXT("New faces bring money or trouble. Sometimes both.")},
	};
}

namespace SpaceNpcSystemsBridge
{
	void NotifyGunfireThreat(const UWorld* World, const FVector& ThreatWorldCm, const float AlertRadiusM, const float Severity01)
	{
		if (World == nullptr || IsNpcLivingShowcaseActive())
		{
			return;
		}
		FLivingWorldDirectorState& State = GetLivingDirectorState(World);
		State.Director.NotifyGunfireEvent(ThreatWorldCm, AlertRadiusM, Severity01);
	}

	void UnregisterLivingNpc(const UWorld* World, const int32 NpcId)
	{
		if (World == nullptr || NpcId <= 0)
		{
			return;
		}
		FLivingWorldDirectorState& State = GetLivingDirectorState(World);
		State.Director.UnregisterNpc(NpcId);
		State.RegisteredNpcIds.Remove(NpcId);
	}

	bool ApplyLivingDirectorToAnimBridge(const UWorld* World, const int32 NpcId, FSpaceNpcAnimBridgeState& InOutBridge)
	{
		if (World == nullptr || NpcId <= 0 || IsNpcLivingShowcaseActive())
		{
			return false;
		}
		const FLivingWorldDirectorState& State = GetLivingDirectorState(World);
		FSpaceNpcLivingDirectorOutput LiveOut;
		if (!State.Director.GetNpcOutput(NpcId, LiveOut))
		{
			return false;
		}
		const bool bHasAlert = (LiveOut.Alert.State != ESpaceCivilianAlertState::Calm);
		const bool bHasSocialOrVendor = LiveOut.SocialCue.bInSocialPair || LiveOut.bHasVendorSession;
		if (!bHasAlert && !bHasSocialOrVendor)
		{
			return false;
		}

		// Preserve Smart-Object slot pose/prop bindings when applying social/vendor cues so IK & seating never glitch.
		const bool bSavedMetaHuman = InOutBridge.bMetaHumanPipelineActive;
		const FVector2D SavedGroundVel = InOutBridge.DesiredGroundVelLocalCm;
		const float SavedViewerDist = InOutBridge.ViewerDistanceCm;
		const bool bSavedInSlot = InOutBridge.bInSmartObjectSlot;
		const FName SavedSlotKind = InOutBridge.ActiveSlotKind;
		const FName SavedHeldProp = InOutBridge.HeldPropId;
		const FSpaceLocomotionLayerSpec SavedLayerSpec = InOutBridge.LayerSpec;

		if (!State.Director.ApplyToAnimBridge(NpcId, InOutBridge))
		{
			return false;
		}

		InOutBridge.bMetaHumanPipelineActive = bSavedMetaHuman;
		InOutBridge.DesiredGroundVelLocalCm = SavedGroundVel;
		InOutBridge.ViewerDistanceCm = SavedViewerDist;
		// Shots nearby are a civilian's alarm. Whoever has a weapon out goes on carrying it as they were.
		static const FName Rifle(TEXT("weapon_rifle")), Pistol(TEXT("weapon_pistol"));
		if (bHasAlert && (SavedHeldProp == Rifle || SavedHeldProp == Pistol))
		{
			InOutBridge.LayerSpec = SavedLayerSpec;
			InOutBridge.HeldPropId = SavedHeldProp;
		}
		// (The day's plan has a cup in it: whoever ran from the shots ran with a hand closed round one that was not there.)
		static const bool bPriorCup = FParse::Param(FCommandLine::Get(), TEXT("PriorCupKept"));
		if (bHasAlert && !bPriorCup) { InOutBridge.HeldPropId = SavedHeldProp; }
		if (!bHasAlert)
		{
			InOutBridge.LayerSpec = SavedLayerSpec;
			if (bSavedInSlot)
			{
				InOutBridge.ActiveSlotKind = SavedSlotKind;
			}
			// The presentation tick has already resolved and attached the
			// actual prop. An empty hand is just as significant as a full
			// one. A stale social suggestion can block all speech gestures.
			static const bool bPriorChatProps=FParse::Param(FCommandLine::Get(),TEXT("PriorChatProps"));
			if (!bPriorChatProps || SavedHeldProp != NAME_None)
			{
				InOutBridge.HeldPropId = SavedHeldProp;
			}
		}
		return true;
	}

	bool QueryAndTickLivingAlert(const UWorld* World, const double LocalSolarHour, const int32 NpcId, FSpaceCivilianAlertRecord& OutAlert)
	{
		if (World == nullptr || NpcId <= 0 || IsNpcLivingShowcaseActive())
		{
			return false;
		}
		FLivingWorldDirectorState& State = GetLivingDirectorState(World);
		TickLivingDirectorForFrame(State, World, LocalSolarHour);
		return State.Director.GetNpcAlertRecord(NpcId, OutAlert);
	}
}

void ASpaceNpc::Settle(ASpaceSite* InSite, const int32 InSpot, const bool bStroller)
{
	Site = InSite;
	MySpot = InSpot;
	bStrolls = bStroller;
	PostCm = FloorAt;
	Dice = (GetTypeHash(Called) ^ (static_cast<uint32>(InSpot + 7) * 2654435761u)) | 1u;
	if (SmartClaimantId <= 0)
	{
		SmartClaimantId = AllocateSmartClaimantId();
	}
	if (RoutineProfile.NpcId <= 0)
	{
		ESpaceNpcRole ParsedRole = ESpaceNpcRole::TransitCommuter;
		FSpaceNpcDailySchedule::RoleFromName(FName(*RawRole), ParsedRole);
		RoutineProfile = FSpaceNpcDailySchedule::MakeProfile(SmartClaimantId, ParsedRole);
	}
	Errand = EErrand::None;
	if (Site && MySpot >= 0)
	{
		// They start the day where they belong, and not all with the same thing next in mind.
		Site->TakeSpot(MySpot, this);
		UsedSpot = MySpot;
		Errand = EErrand::Post;
		ErrandAt = FloorAt;
		ErrandFace = HomeFacing;
		bThere = true;
		ErrandFor = 8.0 + Chance() * 70.0;
		if (Site->PeopleSpots().IsValidIndex(MySpot) && Site->PeopleSpots()[MySpot].bSocial)
		{
			ErrandFor += 84.;
		}
		if (Site->PeopleSpots().IsValidIndex(MySpot) && !Site->PeopleSpots()[MySpot].Windows.IsEmpty())
		{
			ErrandFor = .71 + Chance() * 9.31;
		}
		if (ServicePost(Site, MySpot, RawRole)) { ErrandFor = 1.35 + Chance() * 1.65; }
	}
}

void ASpaceNpc::March(const FVector& ToCm)
{
	MarchCm = ToCm;
	bMarching = true;
	bLeavesWhenBroken = true;
}

void ASpaceNpc::BreakAndRun(const FVector& FromCm)
{
	if (IsOutOfIt() || Mood == EMood::Flee)
	{
		return;
	}
	ReleaseActiveSmartClaim();
	if (SmartClaimantId > 0)
	{
		const double NowSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
		FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector().CancelMicroEncounterForNpc(SmartClaimantId, NowSec, /*bInApplyCooldown=*/true);
		if (!bFighter)
		{
			SpaceNpcSystemsBridge::NotifyGunfireThreat(
				GetWorld(),
				FromCm,
				FSpaceNpcLivingDirector::DefaultGunfireAlertRadiusM,
				1.0f);
		}
	}
	static const TCHAR* Cries[] = {TEXT("Fall back! Fall back!"), TEXT("That's it, we're done here!"), TEXT("Run for it!")};
	Say(Cries[PersonId % 3], 3500.0);
	Mood = EMood::Flee;
	MoodFor = 0.0;
	ThreatCm = FromCm;
	bThere = false;
	Way.Reset();
}

void ASpaceNpc::ReleaseActiveSmartClaim()
{
	BenchVisit.Reset();
	if (Site)
	{
		if (bHasSmartClaim && ActiveSmartClaim.IsValid() && SmartClaimantId > 0)
		{
			if (bArrivedAtSmartSlot && ActiveSmartClaim.bHasSeatHip && GetWorld()) { LeftSlot = ActiveSmartClaim.SlotId; LeftSlotAt = GetWorld()->GetTimeSeconds(); }
			Site->SmartObjects().ReleaseClaim(ActiveSmartClaim.ClaimHandle, SmartClaimantId);
		}
		if (SmartClaimantId > 0)
		{
			Site->Conversations().RemoveNpcFromGroup(SmartClaimantId);
		}
	}
	const bool bEndingLifecycle = IsActorBeingDestroyed()
		|| HasAnyFlags(RF_BeginDestroyed)
		|| (GetWorld() != nullptr && GetWorld()->bIsTearingDown)
		|| IsDead()
		|| bDismissed
		|| bAway;
	// Always release any claimed USpaceCoverSubsystem Division cover slot cleanly (zero leaks on EndPlay/destruction).
	SpaceNpcSystemsBridge::ReleaseDivisionCoverForNpc(this, bEndingLifecycle);
	if (bEndingLifecycle && SmartClaimantId > 0)
	{
		SpaceNpcSystemsBridge::UnregisterLivingNpc(GetWorld(), SmartClaimantId);
	}
	ActiveSmartClaim = FSpaceSmartObjectClaim();
	bHasSmartClaim = false;
	bArrivedAtSmartSlot = false;
	SmartDwellLeft = 0.0;
	SmartHandIKBlend = 0.0f;
	bYieldingConversationForPlayer = false;
}

void ASpaceNpc::EvictSmartClaimForBuilding(const int32 InBuildingId)
{
	if (!bHasSmartClaim || !ActiveSmartClaim.IsValid() || ActiveSmartClaim.BuildingId != InBuildingId)
	{
		return;
	}
	ReleaseActiveSmartClaim();
	if (Errand == EErrand::SmartObject)
	{
		Errand = EErrand::None;
		bThere = true;
		Way.Reset();
		ErrandFor = 0.0;
	}
}

bool ASpaceNpc::TryClaimSmartSlotForShowcase(const uint32 KindMask, const bool bPreferPairedFree)
{
	if (!Site || KindMask == ESpaceSmartSlotKind::None)
	{
		return false;
	}
	if (SmartClaimantId <= 0)
	{
		SmartClaimantId = AllocateSmartClaimantId();
	}
	if (RoutineProfile.NpcId <= 0)
	{
		ESpaceNpcRole ParsedRole = ESpaceNpcRole::TransitCommuter;
		FSpaceNpcDailySchedule::RoleFromName(FName(*RawRole), ParsedRole);
		RoutineProfile = FSpaceNpcDailySchedule::MakeProfile(SmartClaimantId, ParsedRole);
	}

	ReleaseActiveSmartClaim();

	FSpaceSmartObjectClaim NewClaim;
	if (!Site->SmartObjects().ClaimNearestSlot(
		GetActorLocation(),
		250.0f,
		KindMask,
		SmartClaimantId,
		NewClaim,
		false,
		bPreferPairedFree))
	{
		return false;
	}

	if (UsedSpot >= 0)
	{
		Site->LeaveSpot(UsedSpot, this);
		UsedSpot = -1;
	}

	ActiveSmartClaim = MoveTemp(NewClaim);
	bHasSmartClaim = true;
	SmartDwellLeft = 90.0;
	SmartHandIKBlend = 0.0f;
	Site->ScheduleDirector().EvaluateNpc(RoutineProfile, Site->GetSiteTimeOfDayHours(), ActiveScheduleDecision);
	if (!ActiveSmartClaim.HeldPropPool.IsEmpty())
	{
		ActiveScheduleDecision.SuggestedHeldProp = FName(*ActiveSmartClaim.HeldPropPool[0]);
	}

	TArray<FVector> RoutePoints = Site->Route(FloorAt, ActiveSmartClaim.EntryStandWorldCm);
	if (RoutePoints.IsEmpty())
	{
		RoutePoints.Add(ActiveSmartClaim.EntryStandWorldCm);
	}
	Errand = EErrand::SmartObject;
	ErrandAt = ActiveSmartClaim.EntryStandWorldCm;
	ErrandFace = ActiveSmartClaim.FacingWorld;
	ErrandFor = SmartDwellLeft;
	bThere = FVector::Dist(FloorAt, ActiveSmartClaim.EntryStandWorldCm) < 60.0;
	bArrivedAtSmartSlot = bThere;
	Way = MoveTemp(RoutePoints);
	StuckFor = 0.0;
	bBentToWork = false;
	Crouch = 0.0;
	return true;
}

bool ASpaceNpc::OccupySmartSlotImmediate(const int32 SlotId, const double DwellSeconds)
{
	if (!Site || SlotId < 0)
	{
		return false;
	}
	if (SmartClaimantId <= 0)
	{
		SmartClaimantId = AllocateSmartClaimantId();
	}
	if (RoutineProfile.NpcId <= 0)
	{
		ESpaceNpcRole ParsedRole = ESpaceNpcRole::TransitCommuter;
		FSpaceNpcDailySchedule::RoleFromName(FName(*RawRole), ParsedRole);
		RoutineProfile = FSpaceNpcDailySchedule::MakeProfile(SmartClaimantId, ParsedRole);
	}

	ReleaseActiveSmartClaim();

	FSpaceSmartObjectClaim NewClaim;
	if (!Site->SmartObjects().ClaimSlotById(SlotId, SmartClaimantId, NewClaim, false))
	{
		return false;
	}

	const FVector SafeUp = Up.IsNearlyZero() ? FVector::UpVector : Up.GetSafeNormal();
	FVector GroundedEntryCm = NewClaim.EntryStandWorldCm;
	if (GetWorld() && FSpaceDailyLife::SeenCm(*this) < 40000.0)
	{
		if (!FSpaceDailyLife::SlotFloor(*this, GroundedEntryCm, NewClaim.bHasSeatHip))
		{
			Site->SmartObjects().ReleaseClaim(NewClaim.ClaimHandle, SmartClaimantId);
			return false;
		}
		// Reject obstructed SmartObject slots whose upper-body/head clearance is embedded inside a solid wall/pillar.
		FCollisionQueryParams ClearQuery(FName(TEXT("NpcSmartSlotClear")), false, this);
		ClearQuery.AddIgnoredActor(this);
		const FVector AnchorForCheck = NewClaim.bHasSeatHip
			? (NewClaim.SeatHipWorldCm - SafeUp * FMath::Clamp(FVector::DotProduct(NewClaim.SeatHipWorldCm - GroundedEntryCm, SafeUp), 10.0, 95.0))
			: GroundedEntryCm;
		const double TorsoCenterZ = NewClaim.bHasSeatHip ? 105.0 : 122.0;
		const FQuat StandQuat = FRotationMatrix::MakeFromZ(SafeUp).ToQuat();
		if (GetWorld()->OverlapBlockingTestByChannel(
			AnchorForCheck + SafeUp * TorsoCenterZ,
			StandQuat,
			ECC_Visibility,
			FCollisionShape::MakeCapsule(16.f, 32.f),
			ClearQuery))
		{
			Site->SmartObjects().ReleaseClaim(NewClaim.ClaimHandle, SmartClaimantId);
			return false;
		}
	}

	if (UsedSpot >= 0)
	{
		Site->LeaveSpot(UsedSpot, this);
		UsedSpot = -1;
	}

	ActiveSmartClaim = MoveTemp(NewClaim);
	ActiveSmartClaim.EntryStandWorldCm = GroundedEntryCm;
	bHasSmartClaim = true;
	bArrivedAtSmartSlot = true;
	SmartDwellLeft = FMath::Max(DwellSeconds, 15.0);
	SmartHandIKBlend = 1.0f;

	Site->ScheduleDirector().EvaluateNpc(RoutineProfile, Site->GetSiteTimeOfDayHours(), ActiveScheduleDecision);
	if (!ActiveSmartClaim.HeldPropPool.IsEmpty())
	{
		ActiveScheduleDecision.SuggestedHeldProp = FName(*ActiveSmartClaim.HeldPropPool[0]);
	}

	Place(ActiveSmartClaim.EntryStandWorldCm, ActiveSmartClaim.FacingWorld);
	PostCm = ActiveSmartClaim.EntryStandWorldCm;
	HomeFacing = Facing;

	Errand = EErrand::SmartObject;
	ErrandAt = ActiveSmartClaim.EntryStandWorldCm;
	ErrandFace = ActiveSmartClaim.FacingWorld;
	ErrandFor = SmartDwellLeft;
	bThere = true;
	Way.Reset();
	StuckFor = 0.0;
	bBentToWork = false;
	Crouch = 0.0;
	Sitting = ActiveSmartClaim.bHasSeatHip ? 1.0 : 0.0;

	if (ActiveSmartClaim.bHasSeatHip)
	{
		const FVector SeatFloor = ActiveSmartClaim.EntryStandWorldCm;
		const double HipDeltaZ = FVector::DotProduct(ActiveSmartClaim.SeatHipWorldCm - SeatFloor, SafeUp);
		SeatDrop = FMath::Clamp(91.0 - HipDeltaZ, 24.0, 52.0);
	}

	// Sync animation bridge & held prop immediately so frame-0 streamed interior occupants never A-pose or stand inside chairs.
	Present(0.016, 0.0, FVector::ZeroVector, Facing, false);
	if (Body)
	{
		Body->UpdateComponentToWorld();
		Body->TickAnimation(0.05f, false);
		Body->RefreshBoneTransforms();
	}
	return true;
}

bool ASpaceNpc::TryBeginSmartObjectErrand(const double HourOfDay)
{
	if (!Site || Site->RegisteredSmartObjectSlotCount() <= 0 || bDismissed)
	{
		return false;
	}
	if (SmartClaimantId <= 0)
	{
		SmartClaimantId = AllocateSmartClaimantId();
	}
	if (RoutineProfile.NpcId <= 0)
	{
		ESpaceNpcRole ParsedRole = ESpaceNpcRole::TransitCommuter;
		FSpaceNpcDailySchedule::RoleFromName(FName(*RawRole), ParsedRole);
		RoutineProfile = FSpaceNpcDailySchedule::MakeProfile(SmartClaimantId, ParsedRole);
	}

	FSpaceNpcScheduleDecision Decision;
	Site->ScheduleDirector().EvaluateNpc(RoutineProfile, HourOfDay, Decision);
	uint32 KindMask = BuildSlotKindMask(Decision.PreferredSlotKinds);
	if (!IsNpcLivingShowcaseActive() && SmartClaimantId > 0)
	{
		const FLivingWorldDirectorState& SchedLivingState = GetLivingDirectorState(GetWorld());
		FSpaceNpcLivingDirectorOutput SchedLivingOut;
		if (SchedLivingState.Director.GetNpcOutput(SmartClaimantId, SchedLivingOut))
		{
			if (SchedLivingOut.Schedule.PreferredSlotKindMask != ESpaceSmartSlotKind::None)
			{
				KindMask |= SchedLivingOut.Schedule.PreferredSlotKindMask;
			}
			Decision.bPrefersPairedSocialSlot = Decision.bPrefersPairedSocialSlot || SchedLivingOut.Schedule.bPrefersPairedSocial;
			if (Decision.SuggestedHeldProp == NAME_None && SchedLivingOut.Schedule.SuggestedHeldProp != NAME_None)
			{
				Decision.SuggestedHeldProp = SchedLivingOut.Schedule.SuggestedHeldProp;
			}
		}
	}
	const bool bOnShift = ServicePost(Site, MySpot, RawRole);
	if (bOnShift)
	{
		// Stand at the actual hand target behind this employee's counter.
		// A lounge stool or another bartender's register is not a workplace.
		// A side station is a working end of the counter. Its central
		// register can be obstructed by an adjoining wall or another till.
		if (Site->PeopleSpots()[MySpot].Pose == TEXT("serve_side")) { return false; }
		KindMask = RawRole == TEXT("mechanic") ? ESpaceSmartSlotKind::StandWorkbenchRepair :
			(IsDrinkServer(RawRole) || Site->PeopleSpots()[MySpot].bStall || (Site->HasRainPost(MySpot) && RawRole==TEXT("water_merchant")))
				? ESpaceSmartSlotKind::StandVendorCounter : ESpaceSmartSlotKind::None;
		Decision.bPrefersPairedSocialSlot = false;
	}
	else if (Site->RimShuttle())
	{
		KindMask &= ~ESpaceSmartSlotKind::StandVendorCounter;
	}
	if (KindMask == ESpaceSmartSlotKind::None)
	{
		return false;
	}

	FSpaceSmartObjectClaim ClaimedSlot;
	bool bClaimed = false;

	// If preferring a paired social slot, first try joining an already-seated neighbor's partner slot
	// so 2-3 NPC booth, barstool, bench, and desert floor-cushion clusters form organically.
	if (Decision.bPrefersPairedSocialSlot)
	{
		double BestPartnerDistSq = FMath::Square(4500.0);
		int32 BestPartnerSlotId = INDEX_NONE;
		for (AActor* OtherActor : Site->Folk())
		{
			const ASpaceNpc* OtherNpc = Cast<ASpaceNpc>(OtherActor);
			if (!OtherNpc || OtherNpc == this || OtherNpc->IsDead() || !OtherNpc->HasActiveSmartClaim())
			{
				continue;
			}
			const FSpaceSmartObjectClaim& OtherClaim = OtherNpc->GetActiveSmartClaim();
			if ((OtherClaim.SlotKindMask & KindMask) == 0u || OtherClaim.PartnerSlotId == INDEX_NONE)
			{
				continue;
			}
			if (Site->RimShuttle())
			{
				FSpaceSmartObjectClaim Partner;
				if (!Site->SmartObjects().GetSlotInfo(OtherClaim.PartnerSlotId, Partner)
					|| !(Partner.SlotKindMask & KindMask)) { continue; }
			}
			const double DistSq = FVector::DistSquared(OtherClaim.EntryStandWorldCm, FloorAt);
			if (DistSq < BestPartnerDistSq)
			{
				BestPartnerDistSq = DistSq;
				BestPartnerSlotId = OtherClaim.PartnerSlotId;
			}
		}
		if (BestPartnerSlotId != INDEX_NONE)
		{
			bClaimed = Site->SmartObjects().ClaimSlotById(BestPartnerSlotId, SmartClaimantId, ClaimedSlot, false);
		}
	}

	if (!bClaimed)
	{
		bClaimed = Site->SmartObjects().ClaimNearestSlot(
			bOnShift ? Site->PeopleSpots()[MySpot].AtCm : GetActorLocation(),
			bOnShift ? 1.23f : 95.0f,
			KindMask,
			SmartClaimantId,
			ClaimedSlot,
			false,
			Decision.bPrefersPairedSocialSlot);
	}

	if (!bClaimed)
	{
		return false;
	}

	// Whoever has just got up does not sit straight down again in the same place.
	if (!bOnShift && ClaimedSlot.SlotId == LeftSlot && GetWorld() && GetWorld()->GetTimeSeconds() - LeftSlotAt < 180.)
	{
		Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle, SmartClaimantId);
		return false;
	}

	// An incidental seat or errand cannot be in somebody's suite or on
	// the far side of the stair. A trip to an assigned job is distinct.
	if (!bOnShift && ((Site->TernHouse() && !Site->TernHouse()->AllowsPause(*Site,FloorAt,ClaimedSlot.EntryStandWorldCm))
		|| (Site->RainHouse() && !Site->RainHouse()->AllowsPause(*Site,FloorAt,ClaimedSlot.EntryStandWorldCm))))
	{
		Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle, SmartClaimantId);
		return false;
	}

	// The bartender can be between shifts or finishing lunch when a
	// passing customer first sees the counter. Keep that working position
	// free. Customers can still claim a stool or visit an unstaffed till.
	if (!bOnShift && Site->RainHouse() && ClaimedSlot.SlotKindMask==ESpaceSmartSlotKind::StandVendorCounter
		&& (FVector::DistSquared(ClaimedSlot.EntryStandWorldCm,FSpaceRainHouse::World(*Site,FSpaceRainHouse::Post(Rain::EPost::Clerk)))<62.*62.
			|| FVector::DistSquared(ClaimedSlot.EntryStandWorldCm,FSpaceRainHouse::World(*Site,FSpaceRainHouse::Post(Rain::EPost::Server)))<62.*62.))
	{
		Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle,SmartClaimantId);
		return false;
	}
	if (!bOnShift && Site->SaffronRun() && ClaimedSlot.SlotKindMask == ESpaceSmartSlotKind::StandVendorCounter
		&& ClaimedSlot.PartId == TEXT("mkhs_upscale_cocktail_bar_4m")
		&& Site->PeopleSpots().ContainsByPredicate([&](const ASpaceSite::FSpot& Staff)
		{
			return Staff.Pose == TEXT("serve") && IsDrinkServer(Staff.Role)
				&& FVector::DistSquared(Staff.AtCm, ClaimedSlot.EntryStandWorldCm) <= FMath::Square(62.);
		}))
	{
		Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle, SmartClaimantId);
		return false;
	}

	// Validate slot clearance and ground height when within active physics range so NPCs never reserve obstructed seats.
	if (GetWorld() && FSpaceDailyLife::SeenCm(*this) < 15000.0)
	{
		const FVector SafeUp = Up.IsNearlyZero() ? FVector::UpVector : Up.GetSafeNormal();
		if (!FSpaceDailyLife::SlotFloor(*this, ClaimedSlot.EntryStandWorldCm, ClaimedSlot.bHasSeatHip))
		{
			Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle, SmartClaimantId);
			return false;
		}
		FCollisionQueryParams ClearQuery(FName(TEXT("NpcSmartClaimClear")), false, this);
		ClearQuery.AddIgnoredActor(this);
		const FVector AnchorForCheck = ClaimedSlot.bHasSeatHip
			? (ClaimedSlot.SeatHipWorldCm - SafeUp * FMath::Clamp(FVector::DotProduct(ClaimedSlot.SeatHipWorldCm - ClaimedSlot.EntryStandWorldCm, SafeUp), 10.0, 95.0))
			: ClaimedSlot.EntryStandWorldCm;
		const double TorsoCenterZ = ClaimedSlot.bHasSeatHip ? 105.0 : 122.0;
		const FQuat StandQuat = FRotationMatrix::MakeFromZ(SafeUp).ToQuat();
		if (GetWorld()->OverlapBlockingTestByChannel(
			AnchorForCheck + SafeUp * TorsoCenterZ,
			StandQuat,
			ECC_Visibility,
			FCollisionShape::MakeCapsule(16.f, 32.f),
			ClearQuery))
		{
			Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle, SmartClaimantId);
			return false;
		}
	}

	TArray<FVector> RoutePoints = Site->Route(FloorAt, ClaimedSlot.EntryStandWorldCm);
	const double DirectDistCm = FVector::Dist(FloorAt, ClaimedSlot.EntryStandWorldCm);
	if (RoutePoints.IsEmpty())
	{
		if (DirectDistCm > 1200.0)
		{
			Site->SmartObjects().ReleaseClaim(ClaimedSlot.ClaimHandle, SmartClaimantId);
			return false;
		}
		RoutePoints.Add(ClaimedSlot.EntryStandWorldCm);
	}

	if (UsedSpot >= 0 && (!bOnShift || UsedSpot != MySpot))
	{
		Site->LeaveSpot(UsedSpot, this);
		UsedSpot = -1;
	}
	// A work animation at one's own counter retains the real seller for
	// customers, including during a transaction at a paired bar stool.
	if (bOnShift && Site->TakeSpot(MySpot, this)) { UsedSpot = MySpot; }

	ActiveSmartClaim = MoveTemp(ClaimedSlot);
	ActiveScheduleDecision = MoveTemp(Decision);
	bHasSmartClaim = true;
	SmartDwellLeft = FMath::Clamp(static_cast<double>(ActiveScheduleDecision.DwellDurationSec), 18.0, 95.0);
	SmartHandIKBlend = 0.0f;
	Errand = EErrand::SmartObject;
	ErrandAt = ActiveSmartClaim.EntryStandWorldCm;
	ErrandFace = ActiveSmartClaim.FacingWorld;
	ErrandFor = SmartDwellLeft;
	bThere = DirectDistCm < 55.0;
	bArrivedAtSmartSlot = bThere;
	Way = MoveTemp(RoutePoints);
	StuckFor = 0.0;
	bBentToWork = false;
	Crouch = 0.0;
	return true;
}

/** The things people say to one another in the street, for others who have them talk (SpaceDailyStreet.cpp). */
const TCHAR* SpacePassingWords(const int32 Topic, const int32 Line)
{
	return Exchanges[Topic%UE_ARRAY_COUNT(Exchanges)][Line&1];
}

void ASpaceNpc::Begin(const EErrand What, const FVector& AtCm, const double Seconds, const int32 Spot,
	TArray<FVector>* VerifiedPath)
{
	bPavementRoute = false;
	if (!Site)
	{
		return;
	}
	if (What != EErrand::SmartObject && bHasSmartClaim)
	{
		ReleaseActiveSmartClaim();
	}
	// Is there a way there at all?
	// A verified apron crossing can connect two separate islands of the
	// authored walk graph. Keep its swept turns exactly as planned.
	const bool bAisle = (What == EErrand::Inspect || What == EErrand::Browse) && VerifiedPath && !VerifiedPath->IsEmpty()
		&& VerifiedPath->Last().Equals(AtCm,12.)
		&& !VerifiedPath->ContainsByPredicate([](const FVector& Pt){ return Pt.ContainsNaN(); });
	bool bMeasured = false;
	TArray<FVector> There = bAisle ? MoveTemp(*VerifiedPath) : Site->Route(FloorAt, AtCm, &bMeasured);
	if (There.IsEmpty())
	{
		Errand = EErrand::Post;
		ErrandAt = FloorAt;
		bThere = true;
		// Strollers retry a fresh local walk quickly rather than freezing for 30+ s if a distant district was disconnected.
		ErrandFor = bStrolls ? (4.0 + Chance() * 6.0) : (15.0 + Chance() * 20.0);
		return;
	}
	if (UsedSpot >= 0 && UsedSpot != Spot)
	{
		Site->LeaveSpot(UsedSpot, this);
	}
	UsedSpot = Spot;
	if (Spot >= 0)
	{
		Site->TakeSpot(Spot, this);
	}
	Errand = What;
	ErrandAt = AtCm;
	ErrandFor = Seconds;
	ErrandFace = Site->PeopleSpots().IsValidIndex(Spot) ? Site->PeopleSpots()[Spot].Facing : FVector::ZeroVector;
	bThere = FVector::Dist(FloorAt, AtCm) < 40.0;
	// Keep the original graph centreline for near, ordinary foot traffic.
	// The walking controller chooses a side at run time. Do not offset an
	// offset route, change a swept shop aisle, or round a stair landing.
	static const bool bLegacyPassers = FParse::Param(FCommandLine::Get(), TEXT("LegacyPassers"));
	const auto* Place = Site->PeopleSpots().IsValidIndex(Spot) ? &Site->PeopleSpots()[Spot] : nullptr;
	if (!bLegacyPassers && !bThere && NearCm < 2650. && !bAisle && !bMeasured && !bFighter && !bCrew && !bDismissed
		&& !bStreetcarDriver && CanLeavePost() && !IsWatchRole(RawRole) && !IsNpcLivingShowcaseActive()
		&& !InFocus() && !InStreetTalk() && !OnNeighbourWalk() && !bHasSmartClaim
		&& (What == EErrand::Stroll || What == EErrand::Post || What == EErrand::Break || What == EErrand::Browse)
		&& (!Place || (!Place->bSocial && !Place->bWaitingForCar && !Place->Pose.Equals(TEXT("sit"), ESearchCase::IgnoreCase))))
	{
		FVector Last = FloorAt;
		bPavementRoute = true;
		for (const FVector& Node : There)
		{
			const FVector Span = Node - Last;
			if (FMath::Abs(Up.Dot(Span)) > FMath::Max(22., .16*Span.Size())
				|| (Site->TernHouse() && Site->TernHouse()->Passage(*Site,Node))
				|| (Site->RainHouse() && Site->RainHouse()->Passage(*Site,Node)))
			{
				bPavementRoute = false;
				break;
			}
			Last = Node;
		}
		PavementFrame = MAX_uint64;
		WalkPeak = 0.f;
		WalkClosest = 327.f;
	}
	// Each keeps a line of their own along level walks so two going the same way do not tread in one another's steps.
	// Stay centered on stairs, sloped ramps, and narrow elevated catwalks, and validate floor support before shifting.
	const double Lane = (static_cast<int32>(GetTypeHash(Called) % 7) - 3) * 18.0;
	for (int32 Index = 0; !bAisle && !bMeasured && !bPavementRoute && Index + 1 < There.Num(); ++Index)
	{
		if (Site->TernHouse() && Site->TernHouse()->Passage(*Site,There[Index])) { continue; }
		if (Site->RainHouse() && Site->RainHouse()->Passage(*Site,There[Index])) { continue; }
		const FVector PrevPt = Index > 0 ? There[Index - 1] : FloorAt;
		const FVector SpanVec = There[Index + 1] - PrevPt;
		const double SpanVert = FMath::Abs(FVector::DotProduct(SpanVec, Up));
		const FVector FlatSpan = SpanVec - Up * FVector::DotProduct(SpanVec, Up);
		if (FlatSpan.SizeSquared() < 100.0 || SpanVert > 40.0)
		{
			continue;
		}
		const FVector SideVec = FVector::CrossProduct(Up, FlatSpan.GetSafeNormal()).GetSafeNormal();
		const FVector Candidate = There[Index] + SideVec * Lane;
		if (FSpaceDailyLife::SeenCm(*this) < 40000.0)
		{
			FVector Grounded;
			if (FloorUnder(Candidate, Grounded) && FMath::Abs(FVector::DotProduct(Grounded - There[Index], Up)) <= 35.0)
			{
				There[Index] = Grounded;
			}
		}
		else
		{
			There[Index] = Candidate;
		}
	}
	Way = MoveTemp(There);
	StuckFor = 0.0;
}

bool ASpaceNpc::CanLeavePost() const
{
	if (!Site || bStreetcarDriver || ServicePost(Site, MySpot, RawRole)) { return false; }
	if (MySpot==INDEX_NONE && bHasSmartClaim && ActiveSmartClaim.PartId==TEXT("arch_checkout_pos_counter")
		&& Site->Arcades() && Site->Arcades()->Clerk(*this,false).Valid()) { return false; }
	if (!Site->PeopleSpots().IsValidIndex(MySpot)) { return true; }
	const auto& Spot = Site->PeopleSpots()[MySpot];
	return !Spot.bSocial && !Spot.bWaitingForCar && !Spot.Pose.StartsWith(TEXT("q1_driver_"));
}

void ASpaceNpc::NextErrand()
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceChooseErrand);
	if (!Site)
	{
		return;
	}
	if (bHasSmartClaim)
	{
		ReleaseActiveSmartClaim();
	}
	// Back to the counter, or on with a walk broken off for a seat or a purchase.
	if ((VisitPost != INDEX_NONE || !VisitRest.IsEmpty()) && !bCrew && !bDismissed && !bFighter && FSpaceQuarterPatrons::Resume(*this)) { return; }
	if (VisitHome != INDEX_NONE && !bCrew && !bDismissed && !bFighter && Site->PassageWalks()
		&& Site->PassageWalks()->NextVisit(*this))
	{
		if (Site->Patrons()) { Site->Patrons()->Divert(*this); }
		return;
	}
	if (bOnWalks && !bCrew && !bDismissed && !bFighter && Site->Patrons() && Site->Patrons()->Wander(*this)) { return; }
	ASpaceGameMode* Game = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	const double Hour = Site->GetSiteTimeOfDayHours();
	const bool bOnShift = ServicePost(Site, MySpot, RawRole);
	// Carry out the regular meal errand, postponing it briefly for a customer.
	const double Meal = 11.0 + (GetTypeHash(Called) % 6) * 0.7;
	const bool bMealDue = Game && Hour >= Meal && Hour < Meal + 1.5 && MealDay != Game->Books().Day()
		&& (!bOnShift || NearCm > 625.);
	// People on a shared break return to their meeting point between
	// errands. Still allow meals, night routines and a walk after talking.
	if (Site->PeopleSpots().IsValidIndex(MySpot) && Site->PeopleSpots()[MySpot].bSocial &&
		!bDismissed && !bMealDue && Hour >= 5. && Hour < 22.)
	{
		const auto* Person = Game ? Game->Politics().Person(PersonId) : nullptr;
		if ((!Person || Person->StreetDay != Game->Books().Day()) &&
			(UsedSpot != MySpot || NearCm < 1150. || SpaceStreet::SharedBreak(Hour) || Chance() < .63))
		{
			Begin(EErrand::Post, Site->PeopleSpots()[MySpot].AtCm, 44. + Chance()*46., MySpot);
			return;
		}
	}
	// Merchants' customers stop to inspect individual windows. A zero
	// hold denotes a corner, kept as part of this leg to avoid a pause
	// or a chord through a neighbour's front counter. Meals and danger
	// interrupt normally. After leaving the area use the regular network.
	if (!bOnShift && !bDismissed && !bMealDue && Site->PeopleSpots().IsValidIndex(MySpot))
	{
		const auto& Windows = Site->PeopleSpots()[MySpot].Windows;
		const int32 At = Windows.IndexOfByPredicate([&](const auto& Entry)
		{
			return FVector::DistSquared(FloorAt, Entry.AtCm) <= FMath::Square(56.);
		});
		if (At >= 0 && (At != 0 || Chance() < .92))
		{
			int32 Next = At;
			TArray<FVector> ShoppingLeg;
			do
			{
				Next = (Next+1) % Windows.Num();
				ShoppingLeg.Add(Windows[Next].AtCm);
			}
			while (Windows[Next].LookSeconds <= 0. && Next != At);
			const auto& Display = Windows[Next];
			const APawn* Guest = Game ? Game->PlayerCharacter() : nullptr;
			if (Guest && FVector::DistSquared(Display.AtCm, Guest->GetActorLocation()) < FMath::Square(145.))
			{
				// Give the guest room to talk or collect an order.
				Errand = EErrand::Browse;
				ErrandAt = FloorAt;
				ErrandFace = Windows[At].Facing;
				ErrandFor = 1.68 + Chance()*2.21;
				bThere = true;
			}
			else
			{
				Begin(EErrand::Browse, Display.AtCm, Display.LookSeconds*(.68 + Chance()*.77),
					Next == 0 ? MySpot : INDEX_NONE, &ShoppingLeg);
				ErrandFace = Display.Facing;
			}
			CounterSpot = INDEX_NONE;
			return;
		}
	}
	// A lone cook or host can put the till down for a meal on the
	// kitchen side of the bar. Leaving for a seat sometimes put them
	// on the other side of a sealed service counter, unable to return.
	if (bOnShift && bMealDue && !bDismissed && Site->PeopleSpots().IsValidIndex(MySpot)
		&& (IsDrinkServer(RawRole) || Site->HasShuttlePost(MySpot) || Site->HasRainPost(MySpot)
			|| (Site->StreetLife() && Site->StreetLife()->Desk(*this,false)!=StreetVisit::EDesk::None)
			|| (Site->Arcades() && Site->Arcades()->FreightClerk(*this,false)))
		&& FVector::DistSquared(FloorAt, Site->PeopleSpots()[MySpot].AtCm) < FMath::Square(62.))
	{
		MealDay = Game->Books().Day();
		Errand = EErrand::Break;
		ErrandAt = FloorAt;
		ErrandFace = HomeFacing;
		ErrandFor = 24.0 + Chance() * 11.0;
		bThere = true;
		return;
	}
	if (!bDismissed && !IsWatchRole(RawRole) && !(bOnShift && bMealDue) && TryBeginSmartObjectErrand(Hour))
	{
		return;
	}
	if (!Game)
	{
		return;
	}
	const TArray<ASpaceSite::FSpot>& Spots = Site->PeopleSpots();
	const bool bNight = Hour >= 22.0 || Hour < 5.0;
	const bool bRooted = MySpot >= 0 && !Site->SpotReachable(MySpot);
	if (bRooted || Site->NavNodes().IsEmpty())
	{
		// Nowhere they can get to from where they are: they keep their place.
		Errand = EErrand::Post;
		ErrandAt = FloorAt;
		ErrandFace = HomeFacing;
		bThere = true;
		ErrandFor = 30.0 + Chance() * 30.0;
		return;
	}
	if (bDismissed)
	{
		// What they turned out for is over: home.
		AwayFor = 1.0e9;
		Begin(EErrand::Leave, Site->Gate(), 1.0);
		if (Errand == EErrand::Leave)
		{
			return;
		}
	}
	const FSpacePerson* Who = Game->Politics().Person(PersonId);
	const bool bLeader = Who && Who->bLeader;
	const bool bKeeper = Keeps(RawRole) || bLeader || bOnShift;
	const FVector Mine = Spots.IsValidIndex(MySpot) ? Spots[MySpot].AtCm : PostCm;
	const double Roll = Chance();
	const ASpaceShip* Ship = Game->PlayerShip();
	int32 Pad = Site->BusyPad(Ship);
	// In multi-kilometre megacities (Port Meridian, Mos Karran), only mechanics/workers near that pad inspect it.
	if (Pad >= 0 && Site->Pads().IsValidIndex(Pad) && FVector::Dist(FloorAt, Site->Pads()[Pad].CentreCm) > 25000.0)
	{
		Pad = -1;
	}
	// (A ship just in draws a look from a fitter and a hand, not from the whole port.)
	int32 Looking = 0;
	for (AActor* Each : Site->Folk())
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
		Looking += Other && Other != this && Other->Errand == EErrand::Inspect ? 1 : 0;
	}
	Pad = Looking >= 2 ? -1 : Pad;
	const auto AnyNode = [this]()
	{
		const TArray<FVector>& Nodes = Site->NavNodes();
		const int32 Total = Nodes.Num();
		if (Total <= 64)
		{
			return Nodes[static_cast<int32>(Chance() * (Total - 0.01))];
		}
		// Large city walk nets (Port Meridian 5000+ nodes, Mos Karran 1500+ nodes): pick a neighborhood walk node
		// within 180 m and +/-18 m elevation so strollers stay lively in their district instead of routing 4 km across bays.
		FVector BestNode = Nodes[static_cast<int32>(Chance() * (Total - 0.01))];
		double BestDistSq = 1.0e30;
		bool bFoundLocal = false;
		for (int32 Sample = 0; Sample < 16; ++Sample)
		{
			const FVector& Cand = Nodes[static_cast<int32>(Chance() * (Total - 0.01))];
			const FVector Delta = Cand - FloorAt;
			const double Vert = FMath::Abs(FVector::DotProduct(Delta, Up));
			if (Site->TernHouse() && Site->TernHouse()->Passage(*Site,Cand)) { continue; }
			if (Site->RainHouse() && Site->RainHouse()->Passage(*Site,Cand)) { continue; }
			const double HorizSq = (Delta - Up * FVector::DotProduct(Delta, Up)).SizeSquared();
			const bool bLocal = HorizSq >= FMath::Square(500.0) && HorizSq <= FMath::Square(18000.0) && Vert <= 1800.0;
			if (bLocal)
			{
				BestNode = Cand;
				bFoundLocal = true;
				break;
			}
			if (!bFoundLocal && HorizSq >= FMath::Square(400.0) && Delta.SizeSquared() < BestDistSq)
			{
				BestDistSq = Delta.SizeSquared();
				BestNode = Cand;
			}
		}
		return BestNode;
	};
	const auto ToOwnPost = [&](const double Seconds)
	{
		if (MySpot >= 0)
		{
			Begin(EErrand::Post, Mine, Seconds, MySpot);
		}
		else
		{
			Begin(EErrand::Stroll, AnyNode(), 3.0 + Chance() * 8.0);
		}
	};
	// Where the drink is: pick the nearest reachable bartender so megacity districts visit their own cantina.
	FVector BarAt = FloorAt;
	double BestBarDistSq = 1.0e30;
	for (int32 SpotIdx = 0; SpotIdx < Spots.Num(); ++SpotIdx)
	{
		if (Spots[SpotIdx].Role == TEXT("bartender"))
		{
			const double DistSq = FVector::DistSquared(Spots[SpotIdx].AtCm, FloorAt);
			const bool bReach = Site->SpotReachable(SpotIdx);
			const double Weighted = bReach ? DistSq : (DistSq + 1.0e14);
			if (Weighted < BestBarDistSq)
			{
				BestBarDistSq = Weighted;
				BarAt = Spots[SpotIdx].AtCm;
			}
		}
	}
	const bool bEvening = Hour >= 18.0 && Hour < 22.0;
	const auto TakeBreak = [&](const double Seconds, const bool bAtTheBar = false)
	{
		// Somewhere to sit, or failing that to lean, or to stand about.
		const FVector Near = bAtTheBar ? BarAt : FloorAt;
		int32 Spot = Site->FreeSpot(Chance() < 0.7 ? TEXT("sit") : TEXT("lean"), Near, this, Dice);
		Spot = Spot >= 0 ? Spot : Site->FreeSpot(TEXT("lean"), Near, this, Dice);
		Spot = Spot >= 0 ? Spot : Site->FreeSpot(TEXT("traveller"), Near, this, Dice);
		if (Spot >= 0 && Site->TernHouse() && !Site->TernHouse()->AllowsPause(*Site,FloorAt,Spots[Spot].AtCm))
		{
			// Keep a short break on the same gallery. The former random
			// 'nearest traveller' can be directly overhead, two flights up.
			Spot = Spots.IsValidIndex(MySpot) && Site->TernHouse()->AllowsPause(*Site,FloorAt,Spots[MySpot].AtCm)
				? MySpot : INDEX_NONE;
		}
		if (Spot >= 0)
		{
			Begin(EErrand::Break, Spots[Spot].AtCm, Seconds, Spot);
		}
		else
		{
			Begin(EErrand::Stroll, AnyNode(), 6.0 + Chance() * 10.0);
		}
	};
	const auto LookOverShip = [&]()
	{
		if (FSpaceWyvernFitter::LookOver(Ship,*this)) { return; }
		// At the edge of the pad the ship stands on, on the side they come from.
		const ASpaceShip::FPad& On = Site->Pads()[Pad];
		const FVector Out = (FloorAt - On.CentreCm - Up * FVector::DotProduct(FloorAt - On.CentreCm, Up)).GetSafeNormal(UE_SMALL_NUMBER, On.Nose);
		const double Reach = FMath::Max(On.SizeM * 50.0 * 0.62, Ship->Class().HullHalfM.Y * 100.0 + 350.0);
		Begin(EErrand::Inspect, On.CentreCm + FQuat(Up, (Chance() - 0.5) * 1.2).RotateVector(Out) * Reach, 18.0 + Chance() * 16.0);
		InspectClock = 240.0;
	};
	const auto GoHome = [&](const double Seconds)
	{
		AwayFor = Seconds;
		Begin(EErrand::Leave, Site->Gate(), 1.0);
	};
	static const bool bPriorDutyChat = FParse::Param(FCommandLine::Get(), TEXT("PriorDutyChat"));
	const auto TryChat = [&]()
	{
		const auto* GuestHalls=Site->TernHouse();
		if (GuestHalls && GuestHalls->Passage(*Site,FloorAt)) { return false; }
		const auto* Guild=Site->RainHouse();
		if (Guild && Guild->Passage(*Site,FloorAt)) { return false; }
		ASpaceNpc* With = nullptr;
		for (AActor* Each : Site->Folk())
		{
			ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (Other && Other != this && !Other->IsDead() && !Other->bAway && Other->Mood == EMood::Calm && Other->bThere && !Other->ChatWith.IsValid()
				&& !Other->InFocus() && !Other->InStreetTalk() && !Other->OnNeighbourWalk()
				// (A waiter was kept standing at the table for forty seconds by somebody on the way over for a word.)
				&& (bPriorDutyChat || !Other->Daily || !Other->Daily->OnDuty())
				// A conversation stands 1.2 m in front of its host. At a narrow
				// service desk that's the player's one interaction position.
				&& !(Spots.IsValidIndex(Other->MySpot) && Spots[Other->MySpot].Pose==TEXT("serve_side"))
				&& !(Spots.IsValidIndex(Other->MySpot) && Spots[Other->MySpot].bSocial && SpaceStreet::SharedBreak(Hour))
				&& (Other->Errand == EErrand::Post || Other->Errand == EErrand::Break || Other->Errand == EErrand::Browse) && Other->ErrandFor > 6.0
				&& FVector::Dist(Other->FloorAt, FloorAt) < 2200.0 && (!With || FVector::Dist(Other->FloorAt, FloorAt) < FVector::Dist(With->FloorAt, FloorAt)))
			{
				if (GuestHalls && (!GuestHalls->AllowsPause(*Site,FloorAt,Other->FloorAt)
					|| !GuestHalls->AllowsPause(*Site,FloorAt,Other->FloorAt+Other->Facing*120.))) { continue; }
				if (Guild && (Site->HasRainPost(Other->MySpot) || !Guild->AllowsPause(*Site,FloorAt,Other->FloorAt)
					|| !Guild->AllowsPause(*Site,FloorAt,Other->FloorAt+Other->Facing*120.))) { continue; }
				With = Other;
			}
		}
		if (!With)
		{
			return false;
		}
		Begin(EErrand::Chat, With->FloorAt + With->Facing * 120.0, 14.0 + Chance() * 12.0);
		if (Errand != EErrand::Chat)
		{
			return true; // (no way to them: Begin has found something else to do)
		}
		ChatWith = With;
		With->ChatWith = this;
		With->ErrandFor = FMath::Max(With->ErrandFor, 40.0);
		bChatLead = true;
		With->bChatLead = false;
		ChatLine = 0;
		ChatTopic = static_cast<int32>(Chance() * (UE_ARRAY_COUNT(Exchanges) - 0.01));
		// As often as not it is the latest thing to have happened that they talk of.
		const TArray<FSpaceNews>& Heard = Game->Politics().Heard();
		ChatNews.Reset();
		if (Heard.Num() > 0 && Chance() < 0.55)
		{
			const FSpaceNews& Item = Heard[Heard.Num() - 1 - static_cast<int32>(Chance() * (FMath::Min(Heard.Num(), 4) - 0.01))];
			ChatNews = Item.Line;
			bChatNewsPlayers = Item.bPlayers;
		}
		SayClock = 0.0;
		return true;
	};

	if (IsWatchRole(RawRole))
	{
		// The watch is kept in two halves, day and night, turn and turn about down the roll: whoever is off it
		// has a seat near the bar for a while, and then their bed until it is their turn again.
		const int32 Mine2 = WatchKept();
		const bool bOnWatch = Mine2 == 0 ? Hour >= 6.0 && Hour < 18.0 : Hour >= 18.0 || Hour < 6.0;
		const double OffFor = FMath::Fmod(Hour - (Mine2 == 0 ? 18.0 : 6.0) + 24.0, 24.0);
		// The round: another of the watch's places if one is free, else a turn along the walks.
		int32 Spot = Site->FreeSpot(RawRole, AnyNode(), this, Dice);
		if (Spot < 0 && RawRole != TEXT("guard"))
		{
			Spot = Site->FreeSpot(TEXT("guard"), AnyNode(), this, Dice);
		}
		if (!bOnWatch && OffFor < 2.5 && Roll < 0.7)
		{
			TakeBreak(50.0 + Chance() * 40.0, true);
		}
		else if (!bOnWatch)
		{
			GoHome(FMath::Max(12.0 - OffFor, 0.2) * HourSeconds);
		}
		else if (bMealDue)
		{
			MealDay = Game->Books().Day();
			TakeBreak(28.0 + Chance() * 12.0);
		}
		else if (Spot >= 0 && Spot != UsedSpot && Roll < 0.55)
		{
			Begin(EErrand::Patrol, Spots[Spot].AtCm, 16.0 + Chance() * 22.0, Spot);
		}
		else if (Roll < 0.8)
		{
			Begin(EErrand::Patrol, AnyNode(), 8.0 + Chance() * 12.0);
		}
		else
		{
			ToOwnPost(20.0 + Chance() * 25.0);
			Errand = Errand == EErrand::Post ? EErrand::Patrol : Errand;
		}
	}
	else if (bKeeper)
	{
		if (bMealDue)
		{
			MealDay = Game->Books().Day();
			TakeBreak(32.0 + Chance() * 14.0);
		}
		else if (RawRole == TEXT("mechanic") && Pad >= 0 && InspectClock <= 0.0 && UsedSpot == MySpot && bThere)
		{
			LookOverShip();
		}
		else if (bLeader && Roll < 0.3)
		{
			// A turn round the place to see that all is as it should be.
			Begin(EErrand::Patrol, AnyNode(), 6.0 + Chance() * 8.0);
		}
		else
		{
			ToOwnPost(45.0 + Chance() * 70.0);
		}
	}
	else if (IsWorkerRole(RawRole) && !bStrolls)
	{
		if (bNight)
		{
			// Shift over: home until morning.
			const double UntilFive = FMath::Fmod(5.0 + (GetTypeHash(Called) % 3) * 0.4 - Hour + 24.0, 24.0);
			GoHome(UntilFive * HourSeconds);
		}
		else if (bEvening)
		{
			// The day's work done: a seat near the bar, a word with whoever is there, a turn about.
			if (Roll < 0.55)
			{
				TakeBreak(45.0 + Chance() * 50.0, true);
			}
			else if (Roll > 0.8 || !TryChat())
			{
				Begin(EErrand::Stroll, AnyNode(), 4.0 + Chance() * 8.0);
			}
		}
		else if (bMealDue)
		{
			MealDay = Game->Books().Day();
			TakeBreak(30.0 + Chance() * 14.0);
		}
		else if (Pad >= 0 && InspectClock <= 0.0 && Roll < 0.45)
		{
			LookOverShip();
		}
		else if (Roll < 0.5)
		{
			ToOwnPost(28.0 + Chance() * 45.0);
		}
		else if (Roll < 0.75)
		{
			// Something wants doing somewhere else: another hand's place, if nobody is at it.
			int32 Spot = Site->FreeSpot(RawRole, AnyNode(), this, Dice);
			if (Spot < 0 && RawRole != TEXT("worker"))
			{
				Spot = Site->FreeSpot(TEXT("worker"), AnyNode(), this, Dice);
			}
			if (Spot >= 0)
			{
				Begin(EErrand::Browse, Spots[Spot].AtCm, 14.0 + Chance() * 20.0, Spot);
			}
			else
			{
				Begin(EErrand::Stroll, AnyNode(), 4.0 + Chance() * 6.0);
			}
		}
		else
		{
			Begin(EErrand::Stroll, AnyNode(), 3.0 + Chance() * 6.0);
		}
	}
	else
	{
		// Travellers, and anyone with time on their hands.
		if (bNight && Roll < 0.4)
		{
			GoHome((2.0 + Chance() * 4.0) * HourSeconds);
		}
		else if (Roll < (bEvening ? 0.4 : 0.28))
		{
			TakeBreak(30.0 + Chance() * 60.0, bEvening);
		}
		else if (Roll < 0.44 && Site->RimShuttle())
		{
			// A hotel desk, food cart and drinks bar all need different
			// clearances. Only visit a staffed counter on its public side.
			const APawn* Customer = Game->PlayerCharacter();
			int32 Counter = INDEX_NONE;
			FVector QueuePoint, FacingSeller;
			double Best = TNumericLimits<double>::Max();
			for (int32 I = 0; I < Spots.Num(); ++I)
			{
				const auto* Server = Cast<ASpaceNpc>(Site->SpotUser(I));
				if (!IsValid(Server) || Server == this || Server->IsDead() || Server->bAway || !Server->bThere ||
					FVector::DistSquared(Server->FloorAt, Spots[I].AtCm) > FMath::Square(145.)) { continue; }
				for (int32 Lane = 0; Lane < 2; ++Lane)
				{
					FVector Point, Face;
					if (!Site->PlayerSpot(FString::Printf(TEXT("orbit_queue_%02d_%d"), I, Lane), Point, Face)) { break; }
					const double Dist = FVector::Dist(FloorAt, Point);
					if (Dist > 9200. || (Customer && FVector::DistSquared(Customer->GetActorLocation(), Point) < FMath::Square(195.)))
					{
						continue;
					}
					const double Cost = Dist * (.73 + ((Dice + I * 13u + Lane * 31u) % 73u) * .01);
					if (Cost >= Best) { continue; }
					bool bBusy = false;
					for (const auto& Local : Site->Folk())
					{
						const auto* Other = Cast<ASpaceNpc>(Local.Get());
						if (!IsValid(Other) || Other == this || Other->bAway) { continue; }
						if (FVector::DistSquared(Other->FloorAt, Point) < FMath::Square(91.) ||
							(Other->Errand == EErrand::Browse && FVector::DistSquared(Other->ErrandAt, Point) < FMath::Square(104.)))
						{
							bBusy = true;
							break;
						}
					}
					if (bBusy || Site->Route(FloorAt, Point).IsEmpty()) { continue; }
					Counter = I;
					QueuePoint = Point;
					FacingSeller = Face;
					Best = Cost;
				}
			}
			if (Counter != INDEX_NONE)
			{
				Begin(EErrand::Browse, QueuePoint, 12. + Chance() * 20.);
				ErrandFace = FacingSeller;
				CounterSpot = Errand == EErrand::Browse ? Counter : INDEX_NONE;
			}
			else { Begin(EErrand::Stroll, AnyNode(), 4. + Chance() * 6.); }
		}
		else if (Roll < 0.44)
		{
			// To a nearby counter (preferring stalls in the same district on megacities), to see what there is.
			int32 Counter = Site->FreeSpot(Chance() < 0.65 ? TEXT("trader") : TEXT("bartender"), FloorAt, nullptr, Dice);
			if (Counter >= 0 && (Spots[Counter].Pose==TEXT("serve_side") ||
				(Spots.Num() > 24 && FVector::Dist(Spots[Counter].AtCm, FloorAt) > 22000.0)))
			{
				Counter = -1;
			}
			// (FreeSpot wants a free one: a counter with its keeper at it is the kind wanted, so look for one directly.)
			if (Counter < 0)
			{
				const bool bLargeCity = Spots.Num() > 24;
				double BestCounterScore = 1.0e30;
				for (int32 SpotIdx = 0; SpotIdx < Spots.Num(); ++SpotIdx)
				{
					const uint32 Pick = (Dice + SpotIdx * 7u) % FMath::Max(Spots.Num(), 1);
					if (IsCounterRole(Spots[Pick].Role) && Spots[Pick].Pose!=TEXT("serve_side") && Site->SpotReachable(Pick))
					{
						if (!bLargeCity)
						{
							Counter = static_cast<int32>(Pick);
							break;
						}
						const double DistCm = FVector::Dist(Spots[Pick].AtCm, FloorAt);
						const double Jitter = 0.65 + ((Dice + Pick * 13u) % 70u) * 0.01;
						const double Score = DistCm * Jitter;
						if (DistCm <= 22000.0 && Score < BestCounterScore)
						{
							BestCounterScore = Score;
							Counter = static_cast<int32>(Pick);
						}
					}
				}
			}
			if (Counter >= 0)
			{
				Begin(EErrand::Browse, Spots[Counter].AtCm + Spots[Counter].Facing * (Spots[Counter].bStall ? 290.0 : 170.0) + FVector::CrossProduct(Up, Spots[Counter].Facing) * (Chance() - 0.5) * 120.0, 12.0 + Chance() * 20.0);
				ErrandFace = -Spots[Counter].Facing;
				CounterSpot = Errand == EErrand::Browse ? Counter : -1;
			}
			else
			{
				Begin(EErrand::Stroll, AnyNode(), 4.0 + Chance() * 6.0);
			}
		}
		else if (Roll < 0.6)
		{
			// A word with someone near who is not busy.
			if (!TryChat())
			{
				Begin(EErrand::Stroll, AnyNode(), 3.0 + Chance() * 8.0);
			}
		}
		else if (Roll < 0.68 && !bStrolls && MySpot < 0)
		{
			// Off on business of their own, and back later.
			GoHome(40.0 + Chance() * 110.0);
		}
		else if (Roll < 0.8 && MySpot >= 0)
		{
			ToOwnPost(20.0 + Chance() * 50.0);
		}
		else
		{
			Begin(EErrand::Stroll, AnyNode(), 3.0 + Chance() * 9.0);
		}
	}
}

int32 ASpaceNpc::WatchKept() const
{
	if (Watch < 0 && Site)
	{
		// Down the roll of the place's guards as they were posted: the first keeps the day, the next the night, and so on.
		int32 Before = 0;
		for (const AActor* Each : Site->Folk())
		{
			const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (Other == this)
			{
				break;
			}
			Before += Other && IsWatchRole(Other->RawRole) ? 1 : 0;
		}
		Watch = Before % 2;
	}
	return FMath::Max(Watch, 0);
}

FString ASpaceNpc::Day() const
{
	const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const FSpacePerson* Who = Game ? Game->Politics().Person(PersonId) : nullptr;
	const int32 Meal = 11 + static_cast<int32>((GetTypeHash(Called) % 6) * 0.7);
	if (bCrew)
	{
		return TEXT("\"Watch on, watch off, same as any ship. Ask me when we are down somewhere with a bar.\"");
	}
	if (IsWatchRole(RawRole))
	{
		return WatchKept() == 0 ? TEXT("\"Day watch: six to eighteen, on the round. Then a seat by the bar if there is one, and bed.\"")
			: TEXT("\"Night watch: eighteen to six, when the pad is quiet. I sleep while you lot are making noise.\"");
	}
	if (Keeps(RawRole) || ServicePost(Site, MySpot, RawRole) || (Who && Who->bLeader))
	{
		return FString::Printf(TEXT("\"The counter, all the hours there are. I eat about %d and that is when you will not find me.\""), Meal);
	}
	if (IsWorkerRole(RawRole) && !bStrolls)
	{
		return FString::Printf(TEXT("\"On at five, a bite about %d, off at eighteen. The bar till it shuts, and home.\""), Meal);
	}
	return TEXT("\"Waiting on a berth, same as yesterday. I walk, I sit, I look at what I cannot afford.\"");
}

FVector ASpaceNpc::PassingVisitor(const APawn* Visitor, double Dt) const
{
	if (!Visitor || bThere || NearCm>=210. || bAway || !Site || (!Site->SaffronRun() && !Site->TernHouse()) || bStreetcarDriver
		|| Sitting>.05 || IsArrivedAtSmartSlot() || ChatWith.IsValid() || OnNeighbourWalk())
	{
		return FVector::ZeroVector;
	}
	const auto Input=FVector::VectorPlaneProject(Visitor->GetLastMovementInputVector(),Up);
	const auto Direction=Input.GetSafeNormal();
	const auto ToRight=Up.Cross(Direction);
	const auto Gap=GetActorLocation()-Visitor->GetActorLocation();
	if (const auto* Hotel=Site->TernHouse(); Hotel && Hotel->Passage(*Site,FloorAt,true))
	{
		return Hotel->GiveWay(*Site,FloorAt,Gap,Direction,Input.Size(),Dt);
	}
	if (!Site->SaffronRun()) { return FVector::ZeroVector; }
	return ToRight*SpaceStreetPassing::Step(Direction.Dot(Gap),ToRight.Dot(Gap),Up.Dot(Gap),Input.Size(),Dt);
}

void ASpaceNpc::TickLife(const double Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceResidentSchedule);
	if (bStreetcarDriver)
	{
		// The dashboard and operator travel together. Conversations,
		// reactions and attention still run in TickWorld before this.
		Present(Dt, 0., FVector::ZeroVector, HomeFacing, false);
		return;
	}
	ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const double WorldTimeSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	const FVector SafePlanetUp = Up.IsNearlyZero() ? FVector::UpVector : Up.GetSafeNormal();
	FSpaceCivilianMicroBehaviorDirector& BehaviorDir = FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector();
	BehaviorDir.TickIfNeeded(WorldTimeSec);

	if (SmartClaimantId <= 0)
	{
		SmartClaimantId = AllocateSmartClaimantId();
	}
	if (RoutineProfile.NpcId <= 0)
	{
		ESpaceNpcRole ParsedRole = ESpaceNpcRole::TransitCommuter;
		FSpaceNpcDailySchedule::RoleFromName(FName(*RawRole), ParsedRole);
		RoutineProfile = FSpaceNpcDailySchedule::MakeProfile(SmartClaimantId, ParsedRole);
	}

	InspectClock = FMath::Max(InspectClock - Dt, 0.0);
	if (bAway)
	{
		// Gone from the place for a while: home, a shift's sleep, business elsewhere.
		ErrandFor -= Dt;
		if (bDismissed)
		{
			BehaviorDir.ClearNpcState(SmartClaimantId, WorldTimeSec);
			SpaceNpcSystemsBridge::UnregisterLivingNpc(GetWorld(), SmartClaimantId);
			Destroy();
			return;
		}
		if (ErrandFor > 0.0)
		{
			return;
		}
		bAway = false;
		SetActorHiddenInGame(false);
		Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		FloorAt = Site->Gate();
		if (FSpaceDailyLife::SeenCm(*this) < 40000.0)
		{
			FVector GateFloor;
			if (FloorUnder(FloorAt, GateFloor) && FMath::Abs(FVector::DotProduct(GateFloor - FloorAt, Up)) <= 95.0)
			{
				FloorAt = GateFloor;
			}
		}
		Errand = EErrand::None;
	}
	if (Errand == EErrand::None)
	{
		NextErrand();
	}
	Pause = FMath::Max(Pause - Dt, 0.0);
	const APawn* Player = Game ? Game->PlayerCharacter() : nullptr;
	FVector Toward = FVector::ZeroVector;
	if (Player && !FSpaceDailyLife::bNobodyThere)
	{
		const FVector Gap = Player->GetActorLocation() - GetActorLocation();
		Toward = (Gap - Up * FVector::DotProduct(Gap, Up)).GetSafeNormal();
	}
	DetectAmbientGunfireAndShipWash(Game, Player, GetActorLocation(), SafePlanetUp, WorldTimeSec, BehaviorDir);

	// The watch do not care for drawn weapons in their port, and say so.
	if (const ASpaceCharacter* Armed = Cast<ASpaceCharacter>(Player); Armed && bFighter && NearCm < 800.0 && Armed->Held() != ESpaceItem::Hands && SayClock <= 0.0)
	{
		static const TCHAR* Warnings[] = {TEXT("Holster that. This is a quiet port."), TEXT("Guns away, pilot. I will not ask twice."), TEXT("Put it up. Nobody here wants trouble.")};
		Say(Warnings[static_cast<int32>(Chance() * 2.99)], 900.0);
		SayClock = 18.0;
		Pause = FMath::Max(Pause, 3.0);
	}
	const TArray<ASpaceSite::FSpot>& Spots = Site->PeopleSpots();
	const bool bActiveSmartErrand = (Errand == EErrand::SmartObject) && bHasSmartClaim && ActiveSmartClaim.IsValid();
	if (Errand == EErrand::SmartObject && !bActiveSmartErrand)
	{
		ReleaseActiveSmartClaim();
		Errand = EErrand::None;
		bThere = true;
	}
	const bool bSitSpot = !bHasSmartClaim && Spots.IsValidIndex(UsedSpot) && Spots[UsedSpot].Pose.Equals(TEXT("sit"), ESearchCase::IgnoreCase);
	const bool bSeat = bThere && bSitSpot && (Errand == EErrand::Post || Errand == EErrand::Break);
	const bool bSmartSeat = bThere && bActiveSmartErrand && ActiveSmartClaim.bHasSeatHip;

	// --- Living World Director Sync (24h Schedules, 2-NPC Social Pairs, Ship Crew Rosters, Gunfire Alerts) ---
	// Guarded cleanly against -PlanetNpcLivingShowcase so deterministic showcase placements/poses are never disturbed.
	const bool bLivingShowcase = IsNpcLivingShowcaseActive();
	const bool bCivilianNonWatch = !bFighter && !IsWatchRole(RawRole) && !bDismissed;
	FSpaceNpcLivingDirectorOutput LivingOut;
	bool bHasLivingOut = false;
	if (!bLivingShowcase && SmartClaimantId > 0)
	{
		FLivingWorldDirectorState& LivingState = GetLivingDirectorState(GetWorld());
		SeedSiteAnchorsIntoLivingDirector(LivingState, Site, SafePlanetUp);

		FName LivingShipId = NAME_None;
		SyncShipCrewRosterInLivingDirector(LivingState, Game, Site, SmartClaimantId, Called, bCrew, CrewTrade, LivingShipId);

		const FName LiveSlotKind = bActiveSmartErrand
			? ASpaceSite::SlotKindMaskToFName(ActiveSmartClaim.SlotKindMask)
			: (bSeat ? SpaceNpcSlotIds::SitPlazaBench() : NAME_None);
		FSpaceLivingNpcRuntimePose LivingPose;
		LivingPose.WorldLocationCm = FloorAt;
		LivingPose.ForwardWorld = Facing;
		LivingPose.PlanetUpWorld = SafePlanetUp;
		LivingPose.CurrentSlotKind = LiveSlotKind;
		LivingPose.bIsSeated = bSeat || bSmartSeat;
		LivingPose.bIsIdleOrSocializing = bThere && !bAway && Errand != EErrand::Leave && !ChatWith.IsValid();
		LivingPose.bAtVendorCounter = IsCounterRole(RawRole) || (bThere && CounterSpot >= 0);

		if (!LivingState.RegisteredNpcIds.Contains(SmartClaimantId))
		{
			ESpaceNpcRole LivingParsedRole = ESpaceNpcRole::TransitCommuter;
			FSpaceNpcDailySchedule::RoleFromName(FName(*RawRole), LivingParsedRole);
			const ESpaceLivingDutyRole DutyRole = ClassifyLivingDutyRole(RawRole, bCrew, CrewTrade);
			const FSpaceNpcDailyScheduleProfile LivingProfile = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
				SmartClaimantId,
				LivingParsedRole,
				DutyRole,
				LivingShipId);
			LivingState.Director.RegisterNpc(LivingProfile, LivingPose);
			LivingState.RegisteredNpcIds.Add(SmartClaimantId);
		}
		else
		{
			LivingState.Director.UpdateNpcPose(SmartClaimantId, LivingPose);
		}

		TickLivingDirectorForFrame(LivingState, GetWorld(), Site->GetSiteTimeOfDayHours());
		bHasLivingOut = LivingState.Director.GetNpcOutput(SmartClaimantId, LivingOut);
	}

	// --- Living World Director Gunfire-Alert Reaction (Startled -> DuckAndCower -> FleeToSafeZone) ---
	if (bCivilianNonWatch && bHasLivingOut && LivingOut.Alert.State != ESpaceCivilianAlertState::Calm)
	{
		FSpaceDailyLife::Frightened(*this);
		if (bHasSmartClaim)
		{
			ReleaseActiveSmartClaim();
		}
		if (UsedSpot >= 0)
		{
			Site->LeaveSpot(UsedSpot, this);
			UsedSpot = -1;
		}
		if (ASpaceNpc* BrokenChatPartner = Cast<ASpaceNpc>(ChatWith.Get()))
		{
			BrokenChatPartner->ChatWith = nullptr;
		}
		ChatWith = nullptr;
		bBentToWork = false;
		SeatDrop = 42.0;
		Sitting = FMath::FInterpConstantTo(Sitting, 0.0, Dt, 4.5);
		bSoftSteps = true;

		double LivingAlertSpeed = 0.0;
		FVector LivingAlertLook = LivingOut.Alert.LastThreatWorldCm - FloorAt;
		bool bLivingAlertDuck = false;

		if (LivingOut.Alert.State == ESpaceCivilianAlertState::Startled)
		{
			Way.Reset();
			bThere = true;
			Crouch = FMath::FInterpConstantTo(Crouch, 0.0, Dt, 4.0);
		}
		else if (LivingOut.Alert.State == ESpaceCivilianAlertState::DuckAndCower)
		{
			const FVector ToRefugeCover = LivingOut.Alert.AssignedCoverWorldCm - FloorAt;
			const double RefugeDistCm = (ToRefugeCover - SafePlanetUp * FVector::DotProduct(ToRefugeCover, SafePlanetUp)).Size();
			// (Aside from whoever is there already, and only then down: two of them knelt inside each other for eight seconds.)
			const FVector Room = Crouch < .8 && Sitting <= .15 ? GiveRoom(92.) : FVector::ZeroVector;
			if (!Room.IsZero() && (RefugeDistCm <= 85. || (Room | ToRefugeCover) < 0.))
			{
				LivingAlertSpeed = 110.;
				if (!Advance(Room, LivingAlertSpeed, Dt)) { LivingAlertSpeed = 0.; }
				Crouch = FMath::FInterpConstantTo(Crouch, 1.0, Dt, .35);
			}
			else if (RefugeDistCm > 85.0 && Sitting <= 0.15)
			{
				LivingAlertSpeed = static_cast<double>(FMath::Max(LivingOut.ResolvedSpeedCmPerSec, 150.0f)) * GetActorScale3D().X;
				if (!Advance(ToRefugeCover, FMath::Min(LivingAlertSpeed, RefugeDistCm / FMath::Max(Dt, 0.001)), Dt))
				{
					LivingAlertSpeed = 0.0;
					bLivingAlertDuck = true;
				}
				else
				{
					LivingAlertLook = MoveDir;
				}
				Crouch = FMath::FInterpConstantTo(Crouch, 0.45, Dt, 3.5);
			}
			else
			{
				bLivingAlertDuck = true;
				Crouch = FMath::FInterpConstantTo(Crouch, 1.0, Dt, 3.6);
			}
		}
		else
		{
			// ESpaceCivilianAlertState::FleeToSafeZone
			if (Way.IsEmpty() || bThere)
			{
				TArray<FVector> SafeRoute = Site->Route(FloorAt, LivingOut.Alert.AssignedSafeZoneWorldCm);
				if (SafeRoute.IsEmpty())
				{
					const FVector SafeFallback = Site->Refuge(
						LivingOut.Alert.LastThreatWorldCm,
						static_cast<uint32>(SmartClaimantId) * 31u + Dice);
					SafeRoute = Site->Route(FloorAt, SafeFallback);
				}
				if (SafeRoute.IsEmpty())
				{
					SafeRoute.Add(LivingOut.Alert.AssignedSafeZoneWorldCm);
				}
				Way = MoveTemp(SafeRoute);
				bThere = false;
				Errand = EErrand::Stroll;
				ErrandFor = static_cast<double>(LivingOut.Alert.CalmDownCooldownSec);
			}
			if (Sitting <= 0.15)
			{
				Crouch = FMath::FInterpConstantTo(Crouch, 0.0, Dt, 4.0);
				LivingAlertSpeed = static_cast<double>(FMath::Max(LivingOut.ResolvedSpeedCmPerSec, 280.0f)) * GetActorScale3D().X;
				// (The last few metres: beside whoever is there already, not in them. As in TickFlee.)
				if ((Way.Num() == 1 && FVector::Dist(Way[0], FloorAt) < 700. && IsCrowding()) || !FollowRoute(LivingAlertSpeed, Dt))
				{
					bThere = true;
					bLivingAlertDuck = true;
					LivingAlertSpeed = 0.0;
					Crouch = FMath::FInterpConstantTo(Crouch, 1.0, Dt, 3.2);
				}
				else
				{
					LivingAlertLook = MoveDir;
				}
			}
		}

		Present(Dt, LivingAlertSpeed, MoveDir, LivingAlertLook, false);

		if (USpaceAnimInstance* LivingAlertAnim = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr)
		{
			if (bLivingAlertDuck && bIsMetaHumanBody)
			{
				LivingAlertAnim->Ride.bOn = false;
			}
			SpaceNpcSystemsBridge::ApplyLivingDirectorToAnimBridge(GetWorld(), SmartClaimantId, LivingAlertAnim->Bridge);
			if (bLivingAlertDuck)
			{
				LivingAlertAnim->Bridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CombatCoverLow);
			}
			const int32 AlertFaceRank = (ActiveNearFaceSlotIndex != INDEX_NONE)
				? ActiveNearFaceSlotIndex
				: (Site ? Site->ActiveNearFaceLodCount() : 0);
			SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, LivingAlertAnim->Bridge, AlertFaceRank);
		}
		return;
	}

	// --- Phase B VS3 Priority 1: Dynamic Gunfire (<= 22 m) & Starship Thruster-Wash (<= 16 m) Reactions ---
	const bool bHasNearbyCoverHint = Site->SmartObjects().CoverLowPropDefinitionCount() > 0
		&& (bSeat || bSmartSeat || (bThere && CounterSpot >= 0));
	FSpaceCivilianHazardReactionState HazardReaction;
	const bool bHazardReacting = bCivilianNonWatch && BehaviorDir.EvaluateCivilianHazardReaction(
		SmartClaimantId,
		FloorAt,
		SafePlanetUp,
		bHasNearbyCoverHint,
		WorldTimeSec,
		static_cast<float>(Dt),
		HazardReaction);

	if (HazardReaction.bJustRecovered)
	{
		// Calm recovery after 12-20 s: organically resume normal daily circadian routines.
		Crouch = 0.0;
		Errand = EErrand::None;
		bThere = true;
		Way.Reset();
	}
	else if (bHazardReacting)
	{
		if (HazardReaction.bBreakCasualSmartSlot)
		{
			if (bHasSmartClaim)
			{
				ReleaseActiveSmartClaim();
			}
			if (UsedSpot >= 0)
			{
				Site->LeaveSpot(UsedSpot, this);
				UsedSpot = -1;
			}
			if (ASpaceNpc* OldChatPartner = Cast<ASpaceNpc>(ChatWith.Get()))
			{
				OldChatPartner->ChatWith = nullptr;
			}
			ChatWith = nullptr;
			bBentToWork = false;
		}

		if (HazardReaction.bJustTriggered
			|| (!bThere && Way.IsEmpty() && HazardReaction.Action != ESpaceCivilianHazardAction::DuckCover))
		{
			if (HazardReaction.Action == ESpaceCivilianHazardAction::DuckCover)
			{
				Way.Reset();
				bThere = true;
			}
			else
			{
				TArray<FVector> ScatterRoute = Site->Route(FloorAt, HazardReaction.SuggestedScatterTargetWorldCm);
				if (ScatterRoute.IsEmpty())
				{
					const FVector RefugePt = Site->Refuge(
						HazardReaction.HazardOriginWorldCm,
						static_cast<uint32>(SmartClaimantId) * 31u + Dice);
					ScatterRoute = Site->Route(FloorAt, RefugePt);
				}
				if (ScatterRoute.IsEmpty())
				{
					ScatterRoute.Add(HazardReaction.SuggestedScatterTargetWorldCm);
				}
				Way = MoveTemp(ScatterRoute);
				bThere = false;
				Errand = EErrand::Stroll;
				ErrandFor = static_cast<double>(HazardReaction.RecoveryDurationSec);
			}
		}

		SeatDrop = 42.0;
		Sitting = FMath::FInterpConstantTo(Sitting, 0.0, Dt, 4.5);
		bSoftSteps = true;
		double HazardSpeed = 0.0;
		FVector HazardLook = HazardReaction.HazardOriginWorldCm - FloorAt;
		const bool bDuckNow = (HazardReaction.Action == ESpaceCivilianHazardAction::DuckCover) || bThere;
		if (bDuckNow)
		{
			Crouch = FMath::FInterpConstantTo(Crouch, 1.0, Dt, 3.4);
		}
		else if (Sitting <= 0.15)
		{
			Crouch = FMath::FInterpConstantTo(Crouch, 0.0, Dt, 4.0);
			HazardSpeed = static_cast<double>(HazardReaction.TargetSpeedCmPerSec) * GetActorScale3D().X;
			if (!FollowRoute(HazardSpeed, Dt))
			{
				bThere = true;
				HazardSpeed = 0.0;
			}
			else
			{
				HazardLook = MoveDir;
			}
		}

		Present(Dt, HazardSpeed, MoveDir, HazardLook, false);

		if (USpaceAnimInstance* HazardAnimInst = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr)
		{
			const ESpaceLocomotionOverlay ActiveHazardOverlay = bDuckNow
				? ESpaceLocomotionOverlay::CombatCoverLow
				: HazardReaction.SuggestedOverlay;
			if (bDuckNow && bIsMetaHumanBody)
			{
				// Let real GASP/Lyra CombatCoverLow crouch mocap drive MetaHumans instead of legacy CrouchPose.
				HazardAnimInst->Ride.bOn = false;
			}
			FSpaceLocomotionLayerSpec HazardSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ActiveHazardOverlay);
			HazardSpec.PoseSearchDatabaseTag = bDuckNow
				? FSpaceCivilianMicroBehaviorDirector::CombatCoverLowDatabaseTag()
				: HazardReaction.PoseSearchDatabaseTag;
			HazardAnimInst->Bridge.LayerSpec = HazardSpec;
			HazardAnimInst->Bridge.Mood = HazardReaction.RigLogicMappedMood;
			HazardAnimInst->Bridge.Gesture = ESpaceConversationGesture::CrossArmsDefensive;
			HazardAnimInst->Bridge.FacialWeights = HazardReaction.FacialWeights;
			HazardAnimInst->Bridge.bIsSpeaking = false;
			HazardAnimInst->Bridge.bYieldingToPlayer = false;
			HazardAnimInst->Bridge.LookAtWorldCm = HazardReaction.HazardOriginWorldCm + SafePlanetUp * 95.0;
			HazardAnimInst->Bridge.bHasLookAtTarget = true;

			const int32 HazardNearRank = (ActiveNearFaceSlotIndex != INDEX_NONE)
				? ActiveNearFaceSlotIndex
				: (Site ? Site->ActiveNearFaceLodCount() : 0);
			SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, HazardAnimInst->Bridge, HazardNearRank);
		}
		return;
	}

	// Ground standing NPCs onto lifted paved roads (+38 cm), carrier decks (+68 cm), or sloped medina streets
	// once collision is streamed within 250 m (skipping seated bench spots and Smart-Object anchors).
	// (Also under somebody who has got up from a seat and stands there: beside a kerb one foot was 11 cm in the ground until they went.)
	static const bool bPriorRisen = FParse::Param(FCommandLine::Get(), TEXT("PriorRisenFloor"));
	const bool bRisen = !bPriorRisen && !bThere && !bSeat && !bSmartSeat && Sitting < .01 && !BenchVisit && !IsArrivedAtSmartSlot() && Coast.Goes().SizeSquared() < 25. && FSpaceDailyLife::SeenCm(*this) < 6000.;
	if (((bThere && !bSitSpot && !bHasSmartClaim) || bRisen) && !bSeat && FSpaceDailyLife::SeenCm(*this) < 25000.0)
	{
		FVector StandFloor;
		const double Clock = GetWorld()->GetTimeSeconds();
		if ((!Daily || Daily->FeelsForFloor(*this, Clock)) && FloorUnder(FloorAt, StandFloor))
		{
			const double DeltaZ = FVector::DotProduct(StandFloor - FloorAt, Up);
			if (bRisen && FMath::Abs(DeltaZ) < 30.) { FloorAt += Up*FMath::Clamp(DeltaZ, -45.*Dt, 45.*Dt); } // (they are watched: not in one frame)
			else if (FMath::Abs(DeltaZ) > 1.5 && FMath::Abs(DeltaZ) <= 95.0)
			{
				FloorAt = StandFloor;
			}
			if (Daily && FMath::Abs(DeltaZ) < .5) { Daily->FloorIsLevel(*this, Clock); }
		}
	}
	SeatDrop = 42.0;
	Sitting = FMath::FInterpConstantTo(Sitting, (bSeat || bSmartSeat) ? 1.0 : 0.0, Dt, 2.2);
	bSoftSteps = true;
	if (StreetYieldUntil>0. && !bSeat && !bSmartSeat && StepAsideForCar(Dt)) { return; }
	double Speed = 0.0;
	FVector Look = FVector::ZeroVector;

	const auto* GuestHalls=Site->TernHouse();
	const auto* Guild=Site->RainHouse();
	const bool bTransit=(GuestHalls && GuestHalls->Passage(*Site,FloorAt)) || (Guild && Guild->Passage(*Site,FloorAt));
	auto ClearPassage=[&]()
	{
		if (!bTransit || bSeat || bSmartSeat || InFocus() || InStreetTalk() || OnNeighbourWalk()
			|| !(GuestHalls ? GuestHalls->LeavePassage(*Site,FloorAt,Way) : Guild && Guild->LeavePassage(*Site,FloorAt,Way))) { return false; }
		if (auto* With=Cast<ASpaceNpc>(ChatWith.Get())) { With->ChatWith=nullptr; }
		ChatWith=nullptr;
		if (bHasSmartClaim) { ReleaseActiveSmartClaim(); }
		if (UsedSpot>=0) { Site->LeaveSpot(UsedSpot,this); UsedSpot=INDEX_NONE; }
		Errand=EErrand::Stroll;
		ErrandAt=Way.Last();
		ErrandFor=.67;
		ErrandFace=FVector::ZeroVector;
		CounterSpot=INDEX_NONE;
		StuckFor=0.;
		bThere=false;
		return true;
	};
	// A missed target used to turn into a full minute's break at the
	// last successful tread. Walk to the gallery without teleporting.
	if (bThere && bTransit) { ClearPassage(); }

	// Nobody stands still because a stretch of pavement ends.
	if (bOnWalks && !bThere && !bSeat && !bSmartSeat && !bHasSmartClaim && Errand == EErrand::Browse && ErrandFor < .1 && Way.Num() == 1 && Mood == EMood::Calm
		&& FVector::DistSquared(Way[0], FloorAt) < 140.*140. && Site->Patrons()) { Site->Patrons()->Wander(*this); }

	// The player right in front of somebody who only stands there: a step aside.
	if (Daily && !bSeat && !bSmartSeat && FSpaceDailyStreet::GiveRoom(*this, Player, Dt, Speed, Look))
	{
		Present(Dt, Speed, MoveDir, Look, false);
		return;
	}

	// A weapon pointed at them, or somebody to nod to (SpaceDailyNotice.cpp).
	if (Daily && FSpaceDailyStreet::Notice(*this, Player, Dt, !bThere && !bSeat && !bSmartSeat && !bHasSmartClaim && !Daily->Errand, Speed, Look))
	{
		Present(Dt, Speed, Speed > 0. ? MoveDir : FVector::ZeroVector, Look, false);
		return;
	}

	// A load to fetch and carry somewhere (SpaceCarryLife.h).
	if (Daily && Daily->Errand && !bSeat && !bSmartSeat && Daily->Errand->Walk(*this, Dt, Speed, Look))
	{
		Present(Dt, Speed, Speed > 0. ? MoveDir : FVector::ZeroVector, Look, false);
		return;
	}

	// A word with whoever they meet, a look at a shop front, or somebody to walk with.
	if (!bSeat && !bSmartSeat && (!bThere || FSpaceDailyStreet::Leans(*this, Dt)) && FSpaceDailyStreet::Tick(*this, Dt, !bTransit, Speed, Look))
	{
		Present(Dt, Speed, Speed > 0. ? MoveDir : FVector::ZeroVector, Look, false);
		return;
	}

	// --- Phase B VS3 Priority 2: Passing Pedestrian Social Micro-Encounters (2.5-5.5 s, >= 18 s cooldown, pair cap) ---
	FSpaceSocialMicroEncounterView MicroEncView;
	bool bInMicroEncounter = bCivilianNonWatch
		&& !bHasSmartClaim
		&& !bSeat
		&& !bSmartSeat
		&& BehaviorDir.QueryMicroEncounterForNpc(SmartClaimantId, MicroEncView);

	if (!bInMicroEncounter
		&& !bTransit
		&& bCivilianNonWatch
		&& !bThere
		&& !bHasSmartClaim
		&& !bSeat
		&& !bSmartSeat
		&& Sitting <= 0.05
		&& !ChatWith.IsValid()
		&& Errand != EErrand::Leave
		&& !(Daily && Daily->OnDuty())
		&& FSpaceDailyLife::SeenCm(*this) < 14000.0
		&& !BehaviorDir.IsNpcOnEncounterCooldown(SmartClaimantId, WorldTimeSec)
		&& BehaviorDir.ActiveMicroEncounterCount() < BehaviorDir.GetMaxActiveEncounterPairs()
		&& FSpaceCivilianMicroBehaviorDirector::IsMoodCompatibleForMicroEncounter(RoutineProfile.Personality.BaselineMood)
		&& FSpaceCivilianMicroBehaviorDirector::IsActivityCompatibleForMicroEncounter(ActiveScheduleDecision.Activity, ActiveScheduleDecision.bOvernightRest)
		&& (!Site->Streetcars() || Site->Streetcars()->ClearToPause(FloorAt))
		&& Site->Conversations().FindGroupForNpc(SmartClaimantId) == nullptr)
	{
		FSpacePedestrianEncounterCandidate SelfCand;
		SelfCand.NpcId = SmartClaimantId;
		SelfCand.WorldLocationCm = FloorAt;
		SelfCand.EyeWorldCm = GetActorLocation() + SafePlanetUp * 65.0;
		SelfCand.ForwardWorld = Facing;
		SelfCand.PlanetUpWorld = SafePlanetUp;
		SelfCand.Activity = ActiveScheduleDecision.Activity;
		SelfCand.Mood = RoutineProfile.Personality.BaselineMood;
		SelfCand.bIsWalking = true;
		SelfCand.bInSmartObjectSlot = false;
		SelfCand.bIsSeated = false;
		SelfCand.bOvernightRest = ActiveScheduleDecision.bOvernightRest;
		SelfCand.bInConversation = false;

		const double MaxPairDistSq = FMath::Square(static_cast<double>(FSpaceCivilianMicroBehaviorDirector::MicroEncounterTriggerRadiusCm));
		double BestOtherDistSq = MaxPairDistSq + 1.0;
		const ASpaceNpc* BestOtherNpc = nullptr;

		for (AActor* FolkActor : Site->Folk())
		{
			const ASpaceNpc* OtherNpc = Cast<ASpaceNpc>(FolkActor);
			if (!OtherNpc || OtherNpc == this) { continue; }
			const double CandidateDistSq = FVector::DistSquared(OtherNpc->FloorAt, FloorAt);
			if (CandidateDistSq > MaxPairDistSq || CandidateDistSq >= BestOtherDistSq) { continue; }
			if (GuestHalls && !GuestHalls->AllowsPause(*Site,FloorAt,OtherNpc->FloorAt)) { continue; }
			if (Site->Streetcars() && !Site->Streetcars()->ClearToPause(OtherNpc->FloorAt)) { continue; }
			if (OtherNpc->IsDead()
				|| OtherNpc->bAway
				|| OtherNpc->Mood != EMood::Calm
				|| OtherNpc->bThere || OtherNpc->OnNeighbourWalk() || (OtherNpc->Daily && (OtherNpc->Daily->Company() || OtherNpc->Daily->OnDuty()))
				|| OtherNpc->bHasSmartClaim
				|| OtherNpc->Sitting > 0.05
				|| OtherNpc->bFighter
				|| IsWatchRole(OtherNpc->RawRole)
				|| OtherNpc->SmartClaimantId <= 0
				|| OtherNpc->ChatWith.IsValid()
				|| OtherNpc->Errand == EErrand::Leave)
			{
				continue;
			}
			BestOtherDistSq = CandidateDistSq;
			BestOtherNpc = OtherNpc;
		}

		if (BestOtherNpc != nullptr && Site->Conversations().FindGroupForNpc(BestOtherNpc->SmartClaimantId) == nullptr)
		{
			FSpacePedestrianEncounterCandidate OtherCand;
			OtherCand.NpcId = BestOtherNpc->SmartClaimantId;
			OtherCand.WorldLocationCm = BestOtherNpc->FloorAt;
			OtherCand.EyeWorldCm = BestOtherNpc->GetActorLocation() + SafePlanetUp * 65.0;
			OtherCand.ForwardWorld = BestOtherNpc->Facing;
			OtherCand.PlanetUpWorld = SafePlanetUp;
			OtherCand.Activity = BestOtherNpc->ActiveScheduleDecision.Activity;
			OtherCand.Mood = BestOtherNpc->RoutineProfile.Personality.BaselineMood;
			OtherCand.bIsWalking = true;
			OtherCand.bInSmartObjectSlot = false;
			OtherCand.bIsSeated = false;
			OtherCand.bOvernightRest = BestOtherNpc->ActiveScheduleDecision.bOvernightRest;
			OtherCand.bInConversation = false;

			if (BehaviorDir.TryStartSocialMicroEncounter(SelfCand, OtherCand, WorldTimeSec, Dice) != INDEX_NONE)
			{
				bInMicroEncounter = BehaviorDir.QueryMicroEncounterForNpc(SmartClaimantId, MicroEncView);
			}
		}
	}

	if (!bLivingShowcase && !bInMicroEncounter && !bSeat && !bSmartSeat) { FSpaceDailyStreet::KeepOffShip(*this, Game ? Game->PlayerShip() : nullptr); }
	const bool bClearingPad = !bLivingShowcase && !bInMicroEncounter && !bSeat && !bSmartSeat &&
		FSpaceWyvernFitter::KeepClear(Game ? Game->PlayerShip() : nullptr,*this);
	if (bInMicroEncounter)
	{
		BehaviorDir.UpdateEncounterMemberPose(SmartClaimantId, FloorAt, GetActorLocation() + SafePlanetUp * 65.0);
		BehaviorDir.QueryMicroEncounterForNpc(SmartClaimantId, MicroEncView);
		Speed = 0.0;
		Look = MicroEncView.FacingTowardPartnerWorld;
		Crouch = FMath::FInterpConstantTo(Crouch, 0.0, Dt, 3.0);
	}
	else if (!bThere)
	{
		SmartHandIKBlend = FMath::FInterpConstantTo(SmartHandIKBlend, 0.0f, static_cast<float>(Dt), 4.0f);
		// On the way. They stop for someone standing in their path, or who has just spoken to them; and get up before they go.
		FVector Ahead = Way.Num() > 0 ? (Way[0] - FloorAt) : Facing;
		Ahead = (Ahead - Up * FVector::DotProduct(Ahead, Up)).GetSafeNormal(UE_SMALL_NUMBER, Facing);
		const bool bBlocked = NearCm < 160.0 && FVector::DotProduct(Toward, Ahead) > 0.3;
		const FVector Passing = bClearingPad ? FVector::ZeroVector : PassingVisitor(Player,Dt);
		if (!Passing.IsNearlyZero() && Advance(Passing.GetSafeNormal(),Passing.Size(),Dt))
		{
			// A true sidestep with a checked floor. Keep Way and the workplace
			// reservation so the errand continues as soon as the gap opens.
			Speed = Passing.Size();
			Look = Toward;
		}
		else if (!bClearingPad && (Pause > 0.0 || (bBlocked && !(Daily && Daily->StepRound(*this, Player->GetActorLocation(), Ahead, Dt)))))
		{
			if (!Daily || !Daily->TurnsBack(Look)) { Look = Toward; }
		}
		else if (!bClearingPad && Daily && Daily->LetsPast(*this, Dt))
		{
			Speed = 0.; Look = Facing;
		}
		else if (!bClearingPad && Site && Site->Streetcars() && !Way.IsEmpty() &&
			Site->Streetcars()->WaitToCross(FloorAt,Way[0],SpeakerSeed(),Look))
		{
			Speed=0.;
		}
		else if (!bClearingPad && Site && Site->StreetLife() && !Way.IsEmpty() &&
			Site->StreetLife()->HoldForSignal(*Site,FloorAt,Way[0],Look))
		{
			Speed=0.;
		}
		else if (Sitting <= 0.05)
		{
			Speed = Pace * GetActorScale3D().X * (bClearingPad ? 1.48 : Errand == EErrand::Leave ? 1.1 : 1.0);
			if (Daily && !bClearingPad) { Speed *= Daily->Haste(); }
			const bool bStreet = bPavementRoute && NearCm < 2350. && !bTransit && !bClearingPad
				&& bCivilianNonWatch && !bLivingShowcase && !bCrew && !bHasSmartClaim && !bSitSpot
				&& !InFocus() && !InStreetTalk() && !OnNeighbourWalk()
				&& !Way.IsEmpty() && Way.Last().Equals(ErrandAt, 6.) && !FSpaceBodySteps::SetsOff(*this);
			FSpaceDailyLife::Beside(*this);
			const FVector Before = FloorAt;
			const bool bWalking = bStreet ? WalkPavement(Dt, Speed, Look) : FollowRoute(Speed, Dt);
			if (!bWalking)
			{
				bThere = !ClearPassage();
				if (bThere && bActiveSmartErrand)
				{
					bArrivedAtSmartSlot = true;
				}
				Speed = 0.0;
			}
			else if (Daily && !FSpaceBodySteps::SetsOff(*this)) { Speed = Daily->Shown(Speed, FVector::Dist(Before, FloorAt), Dt); }
			if (!bStreet)
			{
				Look = MoveDir;
				static const bool bPriorKeepsAhead = FParse::Param(FCommandLine::Get(), TEXT("PriorKeepsAhead"));
				if (!bPriorKeepsAhead && Daily && bIsMetaHumanBody && Mood == EMood::Calm) { Look = FQuat(Up, -SpacePassBy::KeepsAhead(Daily->Slants())).RotateVector(MoveDir); }
			}
		}
	}
	if (!bInMicroEncounter && bThere)
	{
		ErrandFor -= Dt;
		Look = ErrandFace;
		if (bActiveSmartErrand)
		{
			bArrivedAtSmartSlot = true;
			SmartDwellLeft = FMath::Max(SmartDwellLeft - Dt, 0.0);
			// A streamed shop can remain in view across several long
			// visits. Keep the working counter staffed until the clerk
			// is released by a threat, a change of duty or stream-out.
			if (SmartDwellLeft<=.0 && MySpot==INDEX_NONE && Site &&
				ActiveSmartClaim.PartId==TEXT("arch_checkout_pos_counter") &&
				Site->Arcades() && Site->Arcades()->Clerk(*this).Valid())
			{
				SmartDwellLeft=240.;
			}
			ErrandFor = SmartDwellLeft;
			// Only pedestrians arriving on foot start a turn. A resident
			// instantiated already seated keeps their established pose.
			if (!BenchVisit && !bSmartSeat && bIsMetaHumanBody && !bLivingShowcase && FSpaceDailyLife::SeenCm(*this)<2500.
				&& ActiveSmartClaim.SlotKindMask==ESpaceSmartSlotKind::SitPlazaBench)
			{
				const USpaceAnimInstance* Rig = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
				SpaceBench::FState Turn;
				if (Rig && Rig->HasPilotChairClips() && SpaceBench::Begin(Turn,ActiveSmartClaim,*this,Up,
					GetActorScale3D().Z*90.,Body->GetComponentScale().Z,0.,Rig->HasPlazaTurns()))
				{
					BenchVisit = MakeShared<SpaceBench::FState>(Turn);
				}
			}
			// Someone who was sitting here from the start gets up like everybody else.
			else if (!BenchVisit && bSmartSeat && Sitting>.99 && SmartDwellLeft<1.5 && bIsMetaHumanBody && !bLivingShowcase && FSpaceDailyLife::SeenCm(*this)<2500.)
			{
				const USpaceAnimInstance* Rig = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
				SpaceBench::FState Rise;
				if (Rig && Rig->HasPilotChairClips() && SpaceBench::Settle(Rise,ActiveSmartClaim,Up,Body->GetComponentScale().Z))
				{
					BenchVisit = MakeShared<SpaceBench::FState>(Rise);
				}
			}
			if (BenchVisit)
			{
				// Use the last part of an ordinary break for the rise. Hold
				// the claim until the feet are at its exit, even after a stall.
				BenchVisit->Tick(Dt,SmartDwellLeft<=SpaceBench::FState::RiseDuration && Pause<=0.);
				Sitting = BenchVisit->Sample().Contact;
				if (!BenchVisit->Done()) { ErrandFor = FMath::Max(.01,ErrandFor); }
			}
			if (FVector::DistSquared(FloorAt, ActiveSmartClaim.EntryStandWorldCm) < FMath::Square(180.0))
			{
				// (The last of the way at the pace of a step: from 40 cm off it was 240 cm/s, one jerk and the feet flying after.)
				static const bool bPriorPull = FParse::Param(FCommandLine::Get(), TEXT("PriorSlotPull"));
				const FVector Off = ActiveSmartClaim.EntryStandWorldCm-FloorAt;
				if (bPriorPull || bSmartSeat || Off.SizeSquared() < 1.) { FloorAt = FMath::VInterpTo(FloorAt, ActiveSmartClaim.EntryStandWorldCm, Dt, 6.0); }
				else { FloorAt += Off*FMath::Min(1., FMath::Min(6., 68./Off.Size())*Dt); }
			}
			SmartHandIKBlend = FMath::FInterpConstantTo(
				SmartHandIKBlend,
				ActiveSmartClaim.bHasHandIK ? 1.0f : 0.0f,
				static_cast<float>(Dt),
				2.5f);
			Look = ActiveSmartClaim.FacingWorld;
			if (bYieldingConversationForPlayer && !Toward.IsNearlyZero())
			{
				Look = Toward;
			}
		}
		else
		{
			SmartHandIKBlend = FMath::FInterpConstantTo(SmartHandIKBlend, 0.0f, static_cast<float>(Dt), 4.0f);
		}
		ASpaceNpc* With = Cast<ASpaceNpc>(ChatWith.Get());
		if (With && (With->IsDead() || With->bAway || With->Mood != EMood::Calm))
		{
			ChatWith = nullptr;
			With = nullptr;
			ErrandFor = Errand == EErrand::Chat ? 0.0 : ErrandFor;
		}
		// (In a seat it is the head that turns to somebody, not the whole of them: the chair stays as it is.)
		static const bool bPriorSeatTurn = FParse::Param(FCommandLine::Get(), TEXT("PriorSeatTurn"));
		switch (Errand)
		{
		case EErrand::Chat:
			if (With)
			{
				if (bPriorSeatTurn || (!bSeat && !bSmartSeat)) { Look = With->FloorAt - FloorAt; }
				// One says a thing, the other answers; then perhaps another thing.
				if (bChatLead && SayClock <= 0.0)
				{
					const TCHAR* const* Lines2 = Exchanges[(ChatTopic + ChatLine / 2) % UE_ARRAY_COUNT(Exchanges)];
					if (ChatLine < 2 && !ChatNews.IsEmpty())
					{
						static const TCHAR* Openers[] = {TEXT("You hear? "), TEXT("Word off the pad: "), TEXT("Did it reach you yet? "), TEXT("They are saying it in the bar. ")};
						static const TCHAR* Answers[] = {TEXT("I heard. It will be us next, or it will not."), TEXT("That is the second thing like it this week."),
							TEXT("Somebody always pays for that sort of thing. Usually us."), TEXT("I will believe it when the dock master says it."),
							TEXT("Good, or bad. Ask me when the prices change.")};
						static const TCHAR* OfThePilot[] = {TEXT("Whoever it was, they can drink on me."), TEXT("A stranger with a ship and a temper. We have seen how that ends."),
							TEXT("Keep your voice down. They might be standing on the pad.")};
						if (ChatLine == 0)
						{
							Say(Openers[ChatTopic % UE_ARRAY_COUNT(Openers)] + ChatNews, 750.0);
						}
						else
						{
							With->Say(bChatNewsPlayers ? OfThePilot[ChatTopic % UE_ARRAY_COUNT(OfThePilot)] : Answers[ChatTopic % UE_ARRAY_COUNT(Answers)], 750.0);
						}
					}
					else
					{
						(ChatLine % 2 == 0 ? this : With)->Say(Lines2[ChatLine % 2], 750.0);
					}
					++ChatLine;
					SayClock = 4.6 + Chance() * 1.6;
				}
			}
			break;
		case EErrand::Patrol:
			// Looking about them, this way and that.
			Look = FQuat(Up, 0.9 * FMath::Sin(GetWorld()->GetTimeSeconds() * 0.35 + PersonId)).RotateVector(ErrandFace.IsNearlyZero() ? HomeFacing : ErrandFace);
			break;
		case EErrand::Inspect:
			if (Game && Game->PlayerShip())
			{
				Look = Game->PlayerShip()->GetActorLocation() - GetActorLocation();
				if (FSpaceWyvernFitter::Watch(*Game->PlayerShip(),*this,Look)) { break; }
				if (SayClock <= 0.0 && ErrandFor < 12.0)
				{
					static const TCHAR* Remarks[] = {TEXT("Nice lines. Somebody has looked after her."), TEXT("Scoring on the port side. You have been somewhere lively."),
						TEXT("She will want her coolant lines looked at before long."), TEXT("Tidy landing. We get all sorts.")};
					Say(Remarks[static_cast<int32>(Chance() * 3.99)], 900.0);
					SayClock = 20.0;
				}
			}
			break;
		case EErrand::Leave:
			// Out through the gate, and gone for a while.
			BehaviorDir.ClearNpcState(SmartClaimantId, WorldTimeSec);
			SpaceNpcSystemsBridge::UnregisterLivingNpc(GetWorld(), SmartClaimantId);
			bAway = true;
			SetActorHiddenInGame(true);
			Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			ErrandFor = AwayFor;
			if (UsedSpot >= 0)
			{
				Site->LeaveSpot(UsedSpot, this);
				UsedSpot = -1;
			}
			return;
		default:
			break;
		}
		// Someone has come up to them: turn to them, unless sat down or deep in talk (and not right round, away from a counter).
		const FVector Front = ErrandFace.IsNearlyZero() ? Facing : ErrandFace;
		if (With && Errand != EErrand::Chat && With->bThere && FVector::Dist(With->FloorAt, FloorAt) < 260.0 && !bSeat && !bSmartSeat)
		{
			Look = With->FloorAt - FloorAt;
		}
		else if (!bSeat && !bSmartSeat && Errand != EErrand::Chat && NearCm < 380.0 && !Toward.IsNearlyZero() && FVector::DotProduct(Toward, Front) > -0.5)
		{
			Look = Toward;
		}
		// Those who work with their hands bend to it now and then, and straighten up again.
		// Retired for all Phase B Smart-Object interactions (workbenches & consoles use ContextualAnim + Hand IK!).
		const bool bHandsOn = !bHasSmartClaim
			// The dye fitter's tools and daybook are on a standing bench.
			// A floor inspection here leaves the artisan crouching in air.
			&& (!Site || !Site->HasRainPost(MySpot))
			&& (IsWorkerRole(RawRole) || RawRole == TEXT("mechanic")) && !bSeat && NearCm > 260.0
			// (Somebody pausing on a walk through the new quarters has nothing there to bend over.)
			&& ((Errand == EErrand::Post && UsedSpot == MySpot) || (Errand == EErrand::Browse && CounterSpot < 0 && UsedSpot >= 0) || Errand == EErrand::Inspect);
		if (bHasSmartClaim)
		{
			bBentToWork = false;
			Crouch = 0.0;
		}
		else
		{
			WorkClock -= Dt;
			if (WorkClock <= 0.0)
			{
				bBentToWork = bHandsOn && !bBentToWork && Chance() < 0.75;
				WorkClock = bBentToWork ? 5.0 + Chance() * 8.0 : 4.0 + Chance() * 9.0;
			}
			Crouch = FMath::FInterpConstantTo(Crouch, bHandsOn && bBentToWork ? 1.0 : 0.0, Dt, 2.4);
		}
		// Finish the on-the-spot meal when a guest reaches the counter.
		// This uses the usual meal completion, so the ration is consumed.
		if (Errand == EErrand::Break && NearCm < 395. && (IsDrinkServer(RawRole) ||
			(Site && (Site->HasShuttlePost(MySpot) || Site->HasRainPost(MySpot)
			|| (Site->StreetLife() && Site->StreetLife()->Desk(*this,false)!=StreetVisit::EDesk::None)
			|| (Site->Arcades() && Site->Arcades()->FreightClerk(*this,false)))))
			&& ServicePost(Site, MySpot, RawRole) && !bSeat && !bSmartSeat
			&& FVector::DistSquared(FloorAt, Site->PeopleSpots()[MySpot].AtCm) < FMath::Square(62.))
		{
			ErrandFor = FMath::Min(ErrandFor, .46);
		}
		if (ErrandFor <= 0.0 && Pause <= 0.0)
		{
			if (bHasSmartClaim)
			{
				ReleaseActiveSmartClaim();
			}
			if (With && Errand == EErrand::Chat)
			{
				With->ChatWith = nullptr;
				ChatWith = nullptr;
			}
			FSpacePerson* Me = Game ? Game->Politics().Person(PersonId) : nullptr;
			if (Errand == EErrand::Browse && CounterSpot >= 0 && Me)
			{
				// At a counter with its keeper behind it: something bought, for money, out of the keeper's own stock.
				const ASpaceNpc* Keeper = Cast<ASpaceNpc>(Site->SpotUser(CounterSpot));
				FSpacePerson* Seller = Keeper && Keeper->bThere && !Keeper->IsDead() ? Game->Politics().Person(Keeper->PersonId) : nullptr;
				if (Seller && Seller->Pack.Num() > 0)
				{
					const int32 Pick = static_cast<int32>(Chance() * (Seller->Pack.Num() - 0.01));
					const FSpaceStack Wanted = Seller->Pack.Stacks()[Pick];
					const int32 Price = SpaceItems::Worth(Wanted);
					if (Price > 0 && Price <= 400 && Me->Pack.Credits >= Price && FSpaceInventory::Move(Seller->Pack, Me->Pack, Pick, 1) > 0)
					{
						Me->Pack.Credits -= Price;
						Seller->Pack.Credits += Price;
						Say(FString::Printf(TEXT("One %s. Here."), *SpaceItems::Type(Wanted.Type).Name.ToLower()), 700.0);
					}
				}
			}
			else if (Errand == EErrand::Break && Me && MealDay == Game->Books().Day() && Me->Pack.Remove(TEXT("ration"), 1) > 0)
			{
				// (The meal they sat down to came out of their own pack.)
			}
			CounterSpot = -1;
			bBentToWork = false;
			Errand = EErrand::None;
		}
	}
	else if (!bInMicroEncounter)
	{
		Crouch = FMath::FInterpConstantTo(Crouch, 0.0, Dt, 3.0);
	}
	const bool bLivingSocialActive = bCivilianNonWatch
		&& !bInMicroEncounter
		&& bHasLivingOut
		&& (LivingOut.SocialCue.bInSocialPair || LivingOut.bHasVendorSession);
	static const bool bPriorSocialTurn = FParse::Param(FCommandLine::Get(), TEXT("PriorSeatTurn"));
	if (bLivingSocialActive && bThere && (bPriorSocialTurn || (!bSeat && !bSmartSeat)) && Speed < 1.0 && !LivingOut.SocialCue.FacingDirectionWorld.IsNearlyZero() && !(Daily && Daily->Taken(*this)))
	{
		Look = LivingOut.SocialCue.FacingDirectionWorld;
	}
	Present(Dt, Speed, MoveDir, Look, false);

	// --- Phase B VS3 Post-Present Animation Bridge Overlay (Micro-Encounter, Living Social Pairs, Gaze & Idle Fidgets) ---
	if (USpaceAnimInstance* AnimInst = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr)
	{
		const int32 NearFaceRankArg = (ActiveNearFaceSlotIndex != INDEX_NONE)
			? ActiveNearFaceSlotIndex
			: (Site ? Site->ActiveNearFaceLodCount() : 0);
		bool bRefreshFaceRigLogic = false;

		if (bInMicroEncounter)
		{
			AnimInst->Bridge.LayerSpec.PoseSearchDatabaseTag = MicroEncView.PoseSearchDatabaseTag;
			AnimInst->Bridge.Mood = MicroEncView.Mood;
			AnimInst->Bridge.Gesture = MicroEncView.Gesture;
			AnimInst->Bridge.FacialWeights = MicroEncView.FacialWeights;
			AnimInst->Bridge.bIsSpeaking = MicroEncView.bIsSpeaking;
			AnimInst->Bridge.bYieldingToPlayer = false;
			AnimInst->Bridge.LookAtWorldCm = MicroEncView.LookAtPartnerEyeWorldCm;
			AnimInst->Bridge.bHasLookAtTarget = true;
			bRefreshFaceRigLogic = true;
		}
		else if (bLivingSocialActive
			&& SpaceNpcSystemsBridge::ApplyLivingDirectorToAnimBridge(GetWorld(), SmartClaimantId, AnimInst->Bridge))
		{
			AnimInst->bConversingGesture = LivingOut.SocialCue.bIsSpeaking
				|| (LivingOut.SocialCue.TurnPhase == ESpaceSocialTurnPhase::Gesturing)
				|| (LivingOut.SocialCue.TurnPhase == ESpaceSocialTurnPhase::Nodding);
			bRefreshFaceRigLogic = true;
		}
		else
		{
			const FName ActiveSlotKindFName = bActiveSmartErrand
				? ASpaceSite::SlotKindMaskToFName(ActiveSmartClaim.SlotKindMask)
				: NAME_None;
			const bool bIsStandingIdle = bThere && Speed < 1.0 && !bSeat && !bSmartSeat;
			const bool bAtVendorOrBarCounter = IsCounterRole(RawRole)
				|| ActiveSlotKindFName == SpaceNpcSlotIds::StandVendorCounter()
				|| ActiveSlotKindFName == SpaceNpcSlotIds::SitBarStoolHigh();

			// Priority 3: Player-Proximity Awareness Gaze Tracking (<= 4.5 m, dot > 0.25) & Counter Greeting Pulse.
			FSpacePlayerAwarenessInput AwarenessInput;
			AwarenessInput.NpcId = SmartClaimantId;
			AwarenessInput.AwarenessRole = FSpaceCivilianMicroBehaviorDirector::ClassifyAwarenessRole(
				RawRole,
				bSeat || bSmartSeat,
				bIsStandingIdle,
				ActiveSlotKindFName);
			AwarenessInput.NpcLocationCm = GetActorLocation();
			AwarenessInput.NpcForwardWorld = Facing;
			AwarenessInput.PlanetUpWorld = SafePlanetUp;
			AwarenessInput.bPlayerPresent = (Player != nullptr);
			if (Player != nullptr)
			{
				AwarenessInput.PlayerLocationCm = Player->GetActorLocation();
				AwarenessInput.PlayerEyeWorldCm = Player->GetActorLocation() + SafePlanetUp * 65.0;
			}
			AwarenessInput.bAtVendorOrBarCounter = bAtVendorOrBarCounter;
			AwarenessInput.bInHazardReaction = false;
			AwarenessInput.BaselineMood = RoutineProfile.Personality.BaselineMood;

			const FSpacePlayerAwarenessResult AwarenessResult = BehaviorDir.EvaluatePlayerAwareness(AwarenessInput, WorldTimeSec);
			const bool bLooksAtPlayer = AwarenessResult.bTrackPlayerGaze && (!Daily || Daily->MeetsEye(*this, WorldTimeSec));
			if (bLooksAtPlayer)
			{
				AnimInst->Bridge.LookAtWorldCm = AwarenessResult.LookAtWorldCm;
				AnimInst->Bridge.bHasLookAtTarget = true;
			}

			if (AwarenessResult.bGreetingPulseActive)
			{
				AnimInst->Bridge.Mood = AwarenessResult.EffectiveMood;
				AnimInst->Bridge.Gesture = AwarenessResult.GreetingGesture;
				AnimInst->Bridge.FacialWeights = AwarenessResult.FacialWeights;
				AnimInst->Bridge.bYieldingToPlayer = true;
				// This pulse is a welcoming nod. Preserve its expression and
				// the speaking/listening state already selected by the turn.
				if (!SpaceSpokenFaces::Enabled())
				{
					AnimInst->Bridge.bIsSpeaking = !AnimInst->Bridge.bInSmartObjectSlot;
				}
				bRefreshFaceRigLogic = true;
			}
			else if (bIsStandingIdle
				&& !bActiveSmartErrand
				&& !ChatWith.IsValid()
				&& (!Site->Streetcars() || Site->Streetcars()->ClearToPause(FloorAt))
		&& Site->Conversations().FindGroupForNpc(SmartClaimantId) == nullptr)
			{
				// Priority 4: Standing Idle Micro-Fidget Variety (zero frozen mannequins).
				const bool bAtCounterOrRail = bAtVendorOrBarCounter || CounterSpot >= 0;
				const FSpaceIdleMicroFidgetState FidgetState = FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
					SmartClaimantId,
					WorldTimeSec,
					bAtCounterOrRail,
					FloorAt,
					Facing,
					SafePlanetUp,
					RoutineProfile.Personality.BaselineMood);

				AnimInst->Bridge.Gesture = FidgetState.Gesture;
				AnimInst->Bridge.FacialWeights = FidgetState.FacialWeights;
				// (The points it has them look at are made up: a wrist with nothing on it, ships that are not there. For six seconds somebody with both hands on their hips
				// stared at the empty sky, over a captured stand with a head of its own. Ships that do come over have an act of their own. -PriorGlances has
				// them again.)
				static const bool bPriorGlances = FParse::Param(FCommandLine::Get(), TEXT("PriorGlances"));
				if (!bLooksAtPlayer && FidgetState.bHasLookAtOffset && !(!bPriorGlances && Daily && bIsMetaHumanBody))
				{
					AnimInst->Bridge.LookAtWorldCm = FidgetState.LookAtWorldCm;
					AnimInst->Bridge.bHasLookAtTarget = true;
					AnimInst->HeadYawRad = FidgetState.HeadYawOffsetRad;
					AnimInst->HeadPitchRad = FidgetState.HeadPitchOffsetRad;
				}
				bRefreshFaceRigLogic = true;
			}
		}

		if (bRefreshFaceRigLogic && bIsMetaHumanBody)
		{
			SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, AnimInst->Bridge, NearFaceRankArg);
		}
	}
}

FString ASpaceNpc::Doing() const
{
	if (IsDead())
	{
		return FString();
	}
	if (Berth)
	{
		// (What the ship's mind has them about, in their own words, if anything: on watch, asleep, holding a door.)
		if (!Doing_.Words.IsEmpty() && Doing_.Words != TEXT("on watch"))
		{
			return Doing_.Words;
		}
		return bHasJob ? TEXT("at work on the ship") : Sitting > 0.5 ? TEXT("at their station") : TEXT("at their post");
	}
	switch (Mood)
	{
	case EMood::Fight: return TEXT("fighting");
	case EMood::Search: return TEXT("looking for trouble");
	case EMood::Flee: return TEXT("keeping their head down");
	default: break;
	}
	if (SmartClaimantId > 0)
	{
		if (!IsNpcLivingShowcaseActive() && GetWorld() != nullptr)
		{
			const FLivingWorldDirectorState& DoingLivingState = GetLivingDirectorState(GetWorld());
			FSpaceNpcLivingDirectorOutput DoingLivingOut;
			if (DoingLivingState.Director.GetNpcOutput(SmartClaimantId, DoingLivingOut))
			{
				if (DoingLivingOut.Alert.State == ESpaceCivilianAlertState::Startled)
				{
					return TEXT("startled by gunfire");
				}
				if (DoingLivingOut.Alert.State == ESpaceCivilianAlertState::DuckAndCower)
				{
					return TEXT("ducking for cover");
				}
				if (DoingLivingOut.Alert.State == ESpaceCivilianAlertState::FleeToSafeZone)
				{
					return TEXT("fleeing to safety");
				}
				if (DoingLivingOut.SocialCue.bInSocialPair)
				{
					return TEXT("chatting with a neighbor");
				}
			}
		}
		const FSpaceCivilianMicroBehaviorDirector& BehaviorDir = FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector();
		FSpaceCivilianHazardReactionState ActiveHazard;
		if (BehaviorDir.QueryCivilianHazardReaction(SmartClaimantId, ActiveHazard))
		{
			return ActiveHazard.bShouldCrouchDuck ? TEXT("ducking for cover") : TEXT("getting clear of danger");
		}
		FSpaceSocialMicroEncounterView ActiveEncounter;
		if (BehaviorDir.QueryMicroEncounterForNpc(SmartClaimantId, ActiveEncounter))
		{
			return TEXT("stopping for a quick word");
		}
	}
	if (bCrew)
	{
		return Told == EOrder::Follow ? TEXT("with you") : Told == EOrder::Hold ? TEXT("holding here") : TEXT("going back aboard");
	}
	if (OnNeighbourWalk())
	{
		return !Leading() ? TEXT("heading back") : WaitingForVisitor() ? TEXT("waiting for you") : TEXT("showing you the way");
	}
	const ASpaceNpc* With = Cast<ASpaceNpc>(ChatWith.Get());
	if (With && bThere)
	{
		return FString::Printf(TEXT("talking with %s"), *With->Name());
	}
	switch (Errand)
	{
	case EErrand::Post: return !bThere ? TEXT("going back to work") : Sitting > 0.5 ? TEXT("sitting a while") : RawRole == TEXT("traveller") ? TEXT("passing the time") : TEXT("at work");
	case EErrand::Break: return bThere ? TEXT("taking a break") : TEXT("off for a break");
	case EErrand::Stroll: return TEXT("taking a turn round");
	case EErrand::Chat: return TEXT("going over for a word");
	case EErrand::Patrol: return IsWatchRole(RawRole) ? TEXT("on the round") : TEXT("seeing that all is well");
	case EErrand::Inspect: return bThere ? TEXT("looking over your ship") : TEXT("going to look at your ship");
	case EErrand::Browse: return bThere ? TEXT("seeing what there is") : TEXT("on an errand");
	case EErrand::Leave: return TEXT("on their way home");
	case EErrand::SmartObject: return bArrivedAtSmartSlot ? (ActiveSmartClaim.bHasSeatHip ? TEXT("having a seat") : TEXT("at a station")) : TEXT("heading over");
	default: return FString();
	}
}
