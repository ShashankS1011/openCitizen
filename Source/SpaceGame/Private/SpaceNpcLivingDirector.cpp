#include "SpaceNpcLivingDirector.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceAnimInstance.h"

namespace
{
	constexpr float MetersToCm = 100.0f;
	constexpr float CmToMeters = 0.01f;

	uint32 LivingSplitMix32(uint32 InValue)
	{
		uint32 X = InValue + 0x9E3779B9u;
		X = (X ^ (X >> 16)) * 0x85EBCA6Bu;
		X = (X ^ (X >> 13)) * 0xC2B2AE35u;
		return X ^ (X >> 16);
	}

	float LivingHashUnit01(uint32 InSeed)
	{
		return static_cast<float>(LivingSplitMix32(InSeed) >> 8) * (1.0f / 16777216.0f);
	}

	ESpaceNpcMood ConversationMoodToSmartMood(ESpaceConversationMood InMood)
	{
		switch (InMood)
		{
		case ESpaceConversationMood::Cheerful:
			return ESpaceNpcMood::Cheerful;
		case ESpaceConversationMood::Defensive:
			return ESpaceNpcMood::Defensive;
		case ESpaceConversationMood::Angry:
			return ESpaceNpcMood::Angry;
		case ESpaceConversationMood::Neutral:
		default:
			return ESpaceNpcMood::Neutral;
		}
	}

	uint32 SlotKindMaskFromNames(const TArray<FName>& InSlotKinds)
	{
		uint32 Mask = ESpaceSmartSlotKind::None;
		for (const FName SlotKind : InSlotKinds)
		{
			Mask |= FSpaceSmartObjectRegistry::SlotKindFromString(SlotKind.ToString());
		}
		return Mask;
	}

	bool ParseJsonVectorFieldM(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector& OutVec)
	{
		if (!InObj.IsValid())
		{
			return false;
		}
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (InObj->TryGetArrayField(InField, ArrPtr) && ArrPtr != nullptr && ArrPtr->Num() >= 3)
		{
			OutVec = FVector(
				(*ArrPtr)[0]->AsNumber(),
				(*ArrPtr)[1]->AsNumber(),
				(*ArrPtr)[2]->AsNumber());
			return true;
		}
		const TSharedPtr<FJsonObject>* SubObjPtr = nullptr;
		if (InObj->TryGetObjectField(InField, SubObjPtr) && SubObjPtr != nullptr && SubObjPtr->IsValid())
		{
			double FVal = 0.0;
			double RVal = 0.0;
			double UVal = 0.0;
			if ((*SubObjPtr)->TryGetNumberField(TEXT("f"), FVal)
				&& (*SubObjPtr)->TryGetNumberField(TEXT("r"), RVal)
				&& (*SubObjPtr)->TryGetNumberField(TEXT("u"), UVal))
			{
				OutVec = FVector(FVal, RVal, UVal);
				return true;
			}
			if ((*SubObjPtr)->TryGetNumberField(TEXT("x"), FVal)
				&& (*SubObjPtr)->TryGetNumberField(TEXT("y"), RVal)
				&& (*SubObjPtr)->TryGetNumberField(TEXT("z"), UVal))
			{
				OutVec = FVector(FVal, RVal, UVal);
				return true;
			}
		}
		return false;
	}

	bool IsHourInBlock(double InHour, float InStartHour, float InEndHour)
	{
		if (InStartHour <= InEndHour)
		{
			return InHour >= static_cast<double>(InStartHour) && InHour < static_cast<double>(InEndHour);
		}
		// Wraps across midnight (e.g. 22.5 -> 5.5)
		return InHour >= static_cast<double>(InStartHour) || InHour < static_cast<double>(InEndHour);
	}

	float ComputeBlockDurationHours(float InStartHour, float InEndHour)
	{
		if (InStartHour <= InEndHour)
		{
			return FMath::Max(0.25f, InEndHour - InStartHour);
		}
		return FMath::Max(0.25f, (24.0f - InStartHour) + InEndHour);
	}

	float ComputeHoursIntoBlock(double InHour, float InStartHour, float InEndHour)
	{
		const double StartD = static_cast<double>(InStartHour);
		if (InStartHour <= InEndHour)
		{
			return static_cast<float>(FMath::Max(0.0, InHour - StartD));
		}
		if (InHour >= StartD)
		{
			return static_cast<float>(InHour - StartD);
		}
		return static_cast<float>((24.0 - StartD) + InHour);
	}

	ESpaceConversationGesture PickGestureForSocialPhase(
		ESpaceSocialTurnPhase InPhase,
		ESpaceConversationMood InMood,
		uint32 InHash)
	{
		switch (InPhase)
		{
		case ESpaceSocialTurnPhase::Listening:
			return ESpaceConversationGesture::IdleListen;
		case ESpaceSocialTurnPhase::Nodding:
			return ESpaceConversationGesture::NodAgree;
		case ESpaceSocialTurnPhase::Gesturing:
			switch (InMood)
			{
			case ESpaceConversationMood::Cheerful:
				return ((InHash & 1u) == 0u)
					? ESpaceConversationGesture::LaughCheerful
					: ESpaceConversationGesture::ExplainHands;
			case ESpaceConversationMood::Defensive:
				return ESpaceConversationGesture::CrossArmsDefensive;
			case ESpaceConversationMood::Angry:
				return ESpaceConversationGesture::PointArgumentAngry;
			case ESpaceConversationMood::Neutral:
			default:
				return ESpaceConversationGesture::ExplainHands;
			}
		case ESpaceSocialTurnPhase::Talking:
		default:
			if (InMood == ESpaceConversationMood::Angry)
			{
				return ESpaceConversationGesture::PointArgumentAngry;
			}
			if (InMood == ESpaceConversationMood::Defensive)
			{
				return ESpaceConversationGesture::CrossArmsDefensive;
			}
			return ESpaceConversationGesture::ExplainHands;
		}
	}

	void PopulateSocialCueForParticipant(
		FSpaceSocialCueOutput& OutCue,
		int32 InSelfId,
		int32 InPartnerId,
		const FVector& InSelfLocCm,
		const FVector& InPartnerLocCm,
		const FVector& InPlanetUpWorld,
		FName InAnchorSlotKind,
		bool bInIsSpeaking,
		ESpaceSocialTurnPhase InTurnPhase,
		ESpaceConversationMood InMood,
		float InPhaseElapsedSec,
		uint32 InGestureHash)
	{
		const FVector SafeUp = InPlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
		const float PartnerEyeM = SpaceErgonomicStandards::ResolveEyeHeightM(InAnchorSlotKind, false);
		const FVector PartnerEyeWorldCm = InPartnerLocCm + SafeUp * (PartnerEyeM * MetersToCm);

		FVector FacingDir = FVector::ForwardVector;
		const float FacingYaw = FSpaceNpcLivingDirector::ComputeTangentFacingYawDeg(
			InSelfLocCm,
			InPartnerLocCm,
			SafeUp,
			FacingDir);

		const ESpaceConversationGesture ChosenGesture = PickGestureForSocialPhase(InTurnPhase, InMood, InGestureHash);
		FSpaceConversationFacialWeights Weights = FSpaceConversationDirector::EvaluateFacialWeights(
			InMood,
			bInIsSpeaking,
			ChosenGesture,
			InPhaseElapsedSec,
			false,
			1.0f);

		if (InTurnPhase == ESpaceSocialTurnPhase::Nodding)
		{
			Weights.HeadNod = FMath::Clamp(FMath::Max(Weights.HeadNod, 0.72f), 0.0f, 1.0f);
			Weights.JawTalk = 0.0f;
		}
		else if (InTurnPhase == ESpaceSocialTurnPhase::Talking || InTurnPhase == ESpaceSocialTurnPhase::Gesturing)
		{
			Weights.JawTalk = FMath::Clamp(FMath::Max(Weights.JawTalk, 0.35f), 0.0f, 1.0f);
		}
		else
		{
			Weights.JawTalk = 0.0f;
		}

		OutCue.NpcId = InSelfId;
		OutCue.PartnerNpcId = InPartnerId;
		OutCue.bInSocialPair = true;
		OutCue.bIsSpeaking = bInIsSpeaking;
		OutCue.TurnPhase = InTurnPhase;
		OutCue.Mood = InMood;
		OutCue.Gesture = ChosenGesture;
		OutCue.FacialWeights = Weights;
		OutCue.RigLogicMoodCurves = FSpaceSmartObjectRegistry::GetMoodCurves(ConversationMoodToSmartMood(InMood));
		OutCue.DesiredFacingYawDeg = FacingYaw;
		OutCue.FacingDirectionWorld = FacingDir;
		OutCue.LookAtEyeWorldCm = PartnerEyeWorldCm;
		OutCue.bHasLookAtTarget = true;
	}

	FSpaceShipStationSlot MakeShipStationSlot(
		const TCHAR* InName,
		const TCHAR* InRole,
		const FVector& InSeatM,
		const FVector& InStandM,
		const FVector& InFacing)
	{
		FSpaceShipStationSlot Slot;
		Slot.StationName = FName(InName);
		Slot.RoleTag = FName(InRole);
		Slot.SeatLocalM = InSeatM;
		Slot.StandLocalM = InStandM;
		Slot.FacingLocal = InFacing.GetSafeNormal(1e-4f, FVector::ForwardVector);
		Slot.DutyCategory = FSpaceShipCrewRoster::ClassifyV7StationRole(
			FString(InRole),
			FString(InName),
			Slot.CanonicalSlotKind,
			Slot.bIsSeated,
			Slot.bIsPilotHelm);
		return Slot;
	}
}

// =============================================================================
// SpaceErgonomicStandards
// =============================================================================

namespace SpaceErgonomicStandards
{
	FName SitTurretGunnerSlotKind()
	{
		static const FName SlotName(TEXT("sit_turret_gunner"));
		return SlotName;
	}

	float ResolveEyeHeightM(FName InSlotKind, bool bInCrouching)
	{
		if (bInCrouching)
		{
			return CrouchCoverEyeZM;
		}
		if (InSlotKind == SpaceNpcSlotIds::SitBarStoolHigh())
		{
			return BarStoolSeatPanZM + SeatedEyeAboveSeatPanM; // 1.60 m
		}
		if (InSlotKind == SpaceNpcSlotIds::SitFloorCushion())
		{
			return FloorCushionHipZM + SeatedEyeAboveSeatPanM; // 1.02 m
		}
		if (InSlotKind == SpaceNpcSlotIds::LieBunkSleep())
		{
			return BunkPillowTopZM; // 0.62 m
		}
		if (InSlotKind == SitTurretGunnerSlotKind())
		{
			return ShipTurretGunnerEyeZM; // 1.34 m
		}
		if (InSlotKind == SpaceNpcSlotIds::SitPilotHelm()
			|| InSlotKind == SpaceNpcSlotIds::SitEngineeringChair()
			|| InSlotKind == SpaceNpcSlotIds::SitOfficeChair()
			|| InSlotKind == SpaceNpcSlotIds::SitDinerBooth()
			|| InSlotKind == SpaceNpcSlotIds::SitPlazaBench()
			|| InSlotKind == SpaceNpcSlotIds::SitTransitBench()
			|| InSlotKind == SpaceNpcSlotIds::SitLoungeLow())
		{
			return DiningChairSeatPanZM + SeatedEyeAboveSeatPanM; // 1.32 m
		}
		return StandingEyeZM; // 1.66 m
	}
}

// =============================================================================
// FSpaceSocialPairSession
// =============================================================================

void FSpaceSocialPairSession::RefreshOutputs()
{
	const FVector SafeUp = PlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
	const FVector DeltaCm = NpcBLocationCm - NpcALocationCm;
	const FVector TangentDeltaCm = DeltaCm - SafeUp * FVector::DotProduct(DeltaCm, SafeUp);
	SeparationDistanceM = static_cast<float>(TangentDeltaCm.Size()) * CmToMeters;

	const float SafeTurnDur = FMath::Max(MinTurnDurationSec, TurnDurationSec);
	const float TurnFrac01 = FMath::Clamp(TurnElapsedSec / SafeTurnDur, 0.0f, 1.0f);

	const ESpaceSocialTurnPhase SpeakerPhase =
		(TurnFrac01 >= 0.35f && TurnFrac01 < 0.70f)
			? ESpaceSocialTurnPhase::Gesturing
			: ESpaceSocialTurnPhase::Talking;

	const ESpaceSocialTurnPhase ListenerPhase =
		(TurnFrac01 >= 0.50f && TurnFrac01 < 0.80f)
			? ESpaceSocialTurnPhase::Nodding
			: ESpaceSocialTurnPhase::Listening;

	const bool bAIsSpeaking = (ActiveSpeakerIndex == 0);
	const uint32 HashA = LivingSplitMix32(DeterministicSeed ^ static_cast<uint32>(CompletedTurns * 17 + 3));
	const uint32 HashB = LivingSplitMix32(DeterministicSeed ^ static_cast<uint32>(CompletedTurns * 29 + 11));

	PopulateSocialCueForParticipant(
		CueA,
		NpcAId,
		NpcBId,
		NpcALocationCm,
		NpcBLocationCm,
		SafeUp,
		AnchorSlotKind,
		bAIsSpeaking,
		bAIsSpeaking ? SpeakerPhase : ListenerPhase,
		Mood,
		TurnElapsedSec,
		HashA);

	PopulateSocialCueForParticipant(
		CueB,
		NpcBId,
		NpcAId,
		NpcBLocationCm,
		NpcALocationCm,
		SafeUp,
		AnchorSlotKind,
		!bAIsSpeaking,
		!bAIsSpeaking ? SpeakerPhase : ListenerPhase,
		Mood,
		TurnElapsedSec,
		HashB);
}

// =============================================================================
// FSpaceShipCrewRoster
// =============================================================================

FSpaceShipCrewRoster::FSpaceShipCrewRoster(
	FName InShipId,
	FName InDockedSiteKey,
	const FTransform& InShipWorldTransformCm)
	: ShipId(InShipId)
	, DockedSiteKey(InDockedSiteKey)
	, ShipWorldTransformCm(InShipWorldTransformCm)
{
}

ESpaceShipCrewDuty FSpaceShipCrewRoster::ClassifyV7StationRole(
	const FString& InRoleStr,
	const FString& InNameStr,
	FName& OutCanonicalSlotKind,
	bool& OutIsSeated,
	bool& OutIsPilotHelm)
{
	const FString RoleLow = InRoleStr.ToLower();
	const FString NameLow = InNameStr.ToLower();

	OutIsSeated = true;
	OutIsPilotHelm = false;

	if (RoleLow == TEXT("bunk") || NameLow.Contains(TEXT("bunk")) || NameLow.Contains(TEXT("berth")))
	{
		OutCanonicalSlotKind = SpaceNpcSlotIds::LieBunkSleep();
		OutIsSeated = false;
		return ESpaceShipCrewDuty::OffDutyBunkRest;
	}
	if (RoleLow == TEXT("cargo") || NameLow.Contains(TEXT("cargo")) || NameLow.Contains(TEXT("loader")))
	{
		OutCanonicalSlotKind = SpaceNpcSlotIds::StandCratePickupDrop();
		OutIsSeated = false;
		return ESpaceShipCrewDuty::CargoDeckLoader;
	}
	if (RoleLow == TEXT("preflight") || NameLow.Contains(TEXT("preflight")) || NameLow.Contains(TEXT("deck_check")))
	{
		OutCanonicalSlotKind = SpaceNpcSlotIds::StandConsoleOperate();
		OutIsSeated = false;
		return ESpaceShipCrewDuty::PreflightDeckCheck;
	}
	if (RoleLow == TEXT("pilot") && !NameLow.Contains(TEXT("copilot")))
	{
		OutCanonicalSlotKind = SpaceNpcSlotIds::SitPilotHelm();
		OutIsPilotHelm = true;
		return ESpaceShipCrewDuty::Pilot;
	}
	if (RoleLow == TEXT("gunner") || NameLow.Contains(TEXT("turret")) || NameLow.Contains(TEXT("weapon")) || NameLow.Contains(TEXT("laser")))
	{
		OutCanonicalSlotKind = SpaceErgonomicStandards::SitTurretGunnerSlotKind();
		return ESpaceShipCrewDuty::CopilotWeapons;
	}
	if (RoleLow == TEXT("copilot") || RoleLow == TEXT("navigator") || RoleLow == TEXT("captain") || NameLow.Contains(TEXT("copilot")))
	{
		OutCanonicalSlotKind = SpaceNpcSlotIds::SitPilotHelm();
		return ESpaceShipCrewDuty::CopilotWeapons;
	}
	if (RoleLow == TEXT("engineer") || NameLow.Contains(TEXT("eng")) || NameLow.Contains(TEXT("flight_control")))
	{
		OutCanonicalSlotKind = SpaceNpcSlotIds::SitEngineeringChair();
		return ESpaceShipCrewDuty::FlightEngineer;
	}

	OutCanonicalSlotKind = SpaceNpcSlotIds::SitEngineeringChair();
	return ESpaceShipCrewDuty::FlightEngineer;
}

bool FSpaceShipCrewRoster::LoadFromV7ReportFile(const FString& InReportPath, FString* OutError)
{
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *InReportPath))
	{
		if (OutError)
		{
			*OutError = FString::Printf(TEXT("Failed to read V7 ship report: %s"), *InReportPath);
		}
		return false;
	}

	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		if (OutError)
		{
			*OutError = FString::Printf(TEXT("Invalid JSON in V7 ship report: %s"), *InReportPath);
		}
		return false;
	}

	return LoadFromV7ReportJson(RootObj, OutError);
}

bool FSpaceShipCrewRoster::LoadFromV7ReportJson(const TSharedPtr<FJsonObject>& InRoot, FString* OutError)
{
	if (!InRoot.IsValid())
	{
		if (OutError)
		{
			*OutError = TEXT("Null JSON root object for V7 ship report");
		}
		return false;
	}

	FString ParsedName;
	if (InRoot->TryGetStringField(TEXT("name"), ParsedName) && !ParsedName.IsEmpty())
	{
		ShipId = FName(*ParsedName);
	}

	Stations.Reset();

	const TArray<TSharedPtr<FJsonValue>>* StationArr = nullptr;
	if (InRoot->TryGetArrayField(TEXT("stations"), StationArr) && StationArr != nullptr)
	{
		for (int32 StationIdx = 0; StationIdx < StationArr->Num(); ++StationIdx)
		{
			const TSharedPtr<FJsonObject> StationObj = (*StationArr)[StationIdx].IsValid()
				? (*StationArr)[StationIdx]->AsObject()
				: nullptr;
			if (!StationObj.IsValid())
			{
				continue;
			}

			FString StationNameStr;
			StationObj->TryGetStringField(TEXT("name"), StationNameStr);
			if (StationNameStr.IsEmpty())
			{
				StationNameStr = FString::Printf(TEXT("station_%d"), StationIdx);
			}

			FString RoleStr;
			StationObj->TryGetStringField(TEXT("role"), RoleStr);
			if (RoleStr.IsEmpty())
			{
				RoleStr = TEXT("crew");
			}

			FVector SeatM = FVector::ZeroVector;
			FVector StandM = FVector::ZeroVector;
			FVector FacesVec = FVector::ForwardVector;
			ParseJsonVectorFieldM(StationObj, TEXT("seat"), SeatM);
			if (!ParseJsonVectorFieldM(StationObj, TEXT("stand"), StandM))
			{
				StandM = SeatM - FVector(0.85, 0.0, 0.0);
			}
			ParseJsonVectorFieldM(StationObj, TEXT("faces"), FacesVec);

			FSpaceShipStationSlot NewSlot;
			NewSlot.StationName = FName(*StationNameStr);
			NewSlot.RoleTag = FName(*RoleStr);
			NewSlot.SeatLocalM = SeatM;
			NewSlot.StandLocalM = StandM;
			NewSlot.FacingLocal = FacesVec.GetSafeNormal(1e-4f, FVector::ForwardVector);
			NewSlot.DutyCategory = ClassifyV7StationRole(
				RoleStr,
				StationNameStr,
				NewSlot.CanonicalSlotKind,
				NewSlot.bIsSeated,
				NewSlot.bIsPilotHelm);
			Stations.Add(NewSlot);
		}
	}

	const TArray<TSharedPtr<FJsonValue>>* BunkArr = nullptr;
	if (InRoot->TryGetArrayField(TEXT("bunks"), BunkArr) && BunkArr != nullptr)
	{
		for (int32 BunkIdx = 0; BunkIdx < BunkArr->Num(); ++BunkIdx)
		{
			const TSharedPtr<FJsonObject> BunkObj = (*BunkArr)[BunkIdx].IsValid()
				? (*BunkArr)[BunkIdx]->AsObject()
				: nullptr;
			if (!BunkObj.IsValid())
			{
				continue;
			}

			FVector BunkStandM = FVector::ZeroVector;
			FVector BedM = FVector::ZeroVector;
			FVector BunkFacesVec = FVector::RightVector;
			ParseJsonVectorFieldM(BunkObj, TEXT("point"), BunkStandM);
			ParseJsonVectorFieldM(BunkObj, TEXT("bed"), BedM);
			ParseJsonVectorFieldM(BunkObj, TEXT("faces"), BunkFacesVec);

			FSpaceShipStationSlot BunkSlot;
			BunkSlot.StationName = FName(*FString::Printf(TEXT("bunk_%d"), BunkIdx));
			BunkSlot.RoleTag = FName(TEXT("bunk"));
			BunkSlot.CanonicalSlotKind = SpaceNpcSlotIds::LieBunkSleep();
			BunkSlot.DutyCategory = ESpaceShipCrewDuty::OffDutyBunkRest;
			BunkSlot.SeatLocalM = BedM;
			BunkSlot.StandLocalM = BunkStandM;
			BunkSlot.FacingLocal = BunkFacesVec.GetSafeNormal(1e-4f, FVector::RightVector);
			BunkSlot.bIsSeated = false;
			BunkSlot.bIsPilotHelm = false;
			Stations.Add(BunkSlot);
		}
	}

	EnsureDeckSupportStations();
	ClearAllAssignments();
	return Stations.Num() > 0;
}

void FSpaceShipCrewRoster::PopulateCanonicalV7Layout(FName InShipId)
{
	ShipId = InShipId;
	Stations.Reset();

	const FString IdLow = InShipId.ToString().ToLower();
	if (IdLow.Contains(TEXT("halcyon")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("pilot"), TEXT("pilot"), FVector(20.15, 0.0, 3.18), FVector(19.25, 0.0, 3.18), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("tactical_weapons"), TEXT("gunner"), FVector(18.3, 1.52, 3.18), FVector(17.65, 0.9, 3.18), FVector(0.99, -0.14, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("navigator"), TEXT("navigator"), FVector(18.3, -1.52, 3.18), FVector(17.65, -0.9, 3.18), FVector(0.99, 0.14, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("engineering_bridge"), TEXT("engineer"), FVector(14.5, 1.4, 3.18), FVector(13.8, 0.8, 3.18), FVector(0.0, 1.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("bunk_0"), TEXT("bunk"), FVector(1.2, 1.85, 0.52), FVector(1.2, 0.95, 0.0), FVector(0.0, 1.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("bunk_1"), TEXT("bunk"), FVector(-1.2, 1.85, 0.52), FVector(-1.2, 0.95, 0.0), FVector(0.0, 1.0, 0.0)));
	}
	else if (IdLow.Contains(TEXT("bastion")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("pilot"), TEXT("pilot"), FVector(13.35, 12.4, 16.2), FVector(12.1, 12.4, 16.2), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("captain"), TEXT("captain"), FVector(5.6, 12.4, 16.54), FVector(6.8, 12.4, 16.2), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("flight_control"), TEXT("engineer"), FVector(11.95, 9.25, 16.2), FVector(10.9, 9.8, 16.2), FVector(0.96, 0.28, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("weapons_port"), TEXT("gunner"), FVector(11.95, 15.55, 16.2), FVector(10.9, 15.0, 16.2), FVector(0.96, -0.28, 0.0)));
	}
	else if (IdLow.Contains(TEXT("foundry")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("mining_helm_pilot"), TEXT("pilot"), FVector(20.8, -3.2, 4.2), FVector(19.4, -3.2, 4.2), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("foreman_chair"), TEXT("captain"), FVector(15.2, -4.1, 4.2), FVector(16.2, -3.2, 4.2), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("laser_operator_s"), TEXT("gunner"), FVector(19.4, -0.55, 4.2), FVector(18.6, -1.3, 4.2), FVector(0.9, 0.44, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("refinery_engineer"), TEXT("engineer"), FVector(12.0, -3.2, 4.2), FVector(11.2, -3.2, 4.2), FVector(1.0, 0.0, 0.0)));
	}
	else if (IdLow.Contains(TEXT("sovereign")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("helm_pilot"), TEXT("pilot"), FVector(19.3, 5.6, 3.3), FVector(18.1, 5.6, 3.3), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("captain_throne"), TEXT("captain"), FVector(14.2, 6.45, 3.3), FVector(15.2, 5.6, 3.3), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("cic_gunner_p"), TEXT("gunner"), FVector(18.2, 3.15, 3.3), FVector(17.5, 3.8, 3.3), FVector(0.85, -0.52, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("cic_engineer"), TEXT("engineer"), FVector(16.0, 7.8, 3.3), FVector(15.4, 7.1, 3.3), FVector(0.85, 0.52, 0.0)));
	}
	else if (IdLow.Contains(TEXT("nightjar")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("pilot_center"), TEXT("pilot"), FVector(10.85, 0.0, 0.28), FVector(9.6, 0.0, 0.0), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("ewar_port"), TEXT("navigator"), FVector(8.55, -1.08, 0.22), FVector(7.5, -0.55, 0.0), FVector(0.96, 0.28, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("tac_gunner_stbd"), TEXT("gunner"), FVector(8.55, 1.08, 0.22), FVector(7.5, 0.55, 0.0), FVector(0.96, -0.28, 0.0)));
	}
	else if (IdLow.Contains(TEXT("kestrel")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("pilot"), TEXT("pilot"), FVector(10.18, -3.8, 0.2), FVector(4.2, -0.6, 0.0), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("wso_recon"), TEXT("gunner"), FVector(7.28, -3.8, 0.44), FVector(4.2, -0.6, 0.0), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("jumpseat"), TEXT("engineer"), FVector(0.0, -1.35, 0.0), FVector(0.0, -0.45, 0.0), FVector(0.0, 1.0, 0.0)));
	}
	else if (IdLow.Contains(TEXT("shrike")))
	{
		Stations.Add(MakeShipStationSlot(TEXT("pilot"), TEXT("pilot"), FVector(1.15, 0.0, 0.0), FVector(1.78, -1.65, -1.18), FVector(1.0, 0.0, 0.0)));
	}
	else
	{
		// Default canonical Wyvern V7 light freighter/courier layout
		Stations.Add(MakeShipStationSlot(TEXT("pilot"), TEXT("pilot"), FVector(6.72, 0.0, 0.0), FVector(5.85, 0.0, 0.0), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("copilot"), TEXT("navigator"), FVector(5.55, -0.76, 0.0), FVector(5.55, -0.1, 0.0), FVector(1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("engineer"), TEXT("engineer"), FVector(0.52, 0.85, 0.0), FVector(0.52, 0.85, 0.0), FVector(0.0, 1.0, 0.0)));
		Stations.Add(MakeShipStationSlot(TEXT("bunk_0"), TEXT("bunk"), FVector(2.55, 1.52, 0.52), FVector(2.55, 0.85, 0.0), FVector(0.0, -1.0, 0.0)));
	}

	EnsureDeckSupportStations();
	ClearAllAssignments();
}

int32 FSpaceShipCrewRoster::AddStation(const FSpaceShipStationSlot& InStation)
{
	FSpaceShipStationSlot Copy = InStation;
	Copy.AssignedNpcId = INDEX_NONE;
	return Stations.Add(Copy);
}

void FSpaceShipCrewRoster::EnsureDeckSupportStations()
{
	bool bHasCargoDeck = false;
	bool bHasPreflight = false;
	bool bHasBunk = false;

	for (const FSpaceShipStationSlot& Slot : Stations)
	{
		if (Slot.DutyCategory == ESpaceShipCrewDuty::CargoDeckLoader)
		{
			bHasCargoDeck = true;
		}
		else if (Slot.DutyCategory == ESpaceShipCrewDuty::PreflightDeckCheck)
		{
			bHasPreflight = true;
		}
		else if (Slot.DutyCategory == ESpaceShipCrewDuty::OffDutyBunkRest)
		{
			bHasBunk = true;
		}
	}

	if (!bHasCargoDeck)
	{
		Stations.Add(MakeShipStationSlot(
			TEXT("cargo_deck_ramp_0"),
			TEXT("cargo"),
			FVector(-4.2, -1.4, 0.0),
			FVector(-4.2, -1.4, 0.0),
			FVector(-1.0, 0.0, 0.0)));
		Stations.Add(MakeShipStationSlot(
			TEXT("cargo_deck_bay_1"),
			TEXT("cargo"),
			FVector(-2.4, 1.4, 0.0),
			FVector(-2.4, 1.4, 0.0),
			FVector(0.0, -1.0, 0.0)));
	}

	if (!bHasPreflight)
	{
		Stations.Add(MakeShipStationSlot(
			TEXT("preflight_deck_console_0"),
			TEXT("preflight"),
			FVector(2.2, -1.8, 0.0),
			FVector(2.2, -1.8, 0.0),
			FVector(0.0, -1.0, 0.0)));
		Stations.Add(MakeShipStationSlot(
			TEXT("preflight_hull_workbench_1"),
			TEXT("preflight"),
			FVector(-0.8, 2.2, 0.0),
			FVector(-0.8, 2.2, 0.0),
			FVector(0.0, 1.0, 0.0)));
		Stations.Last().CanonicalSlotKind = SpaceNpcSlotIds::StandWorkbenchRepair();
	}

	if (!bHasBunk)
	{
		Stations.Add(MakeShipStationSlot(
			TEXT("crew_berth_0"),
			TEXT("bunk"),
			FVector(1.5, 1.6, SpaceErgonomicStandards::BunkMattressSurfaceZM),
			FVector(1.5, 0.9, 0.0),
			FVector(0.0, -1.0, 0.0)));
	}
}

bool FSpaceShipCrewRoster::AddCrewMember(int32 InNpcId, FName InCallsign, ESpaceShipCrewDuty InPrimaryDuty)
{
	if (InNpcId == INDEX_NONE)
	{
		return false;
	}
	for (const FSpaceShipCrewMember& Existing : Crew)
	{
		if (Existing.NpcId == InNpcId)
		{
			return false;
		}
	}

	FSpaceShipCrewMember Member;
	Member.NpcId = InNpcId;
	Member.Callsign = InCallsign;
	Member.PrimaryDuty = InPrimaryDuty;
	Member.ActiveDuty = InPrimaryDuty;
	Member.WatchOffsetHours = (LivingHashUnit01(static_cast<uint32>(InNpcId) * 2654435761u) - 0.5f) * 1.5f;
	Crew.Add(Member);
	return true;
}

bool FSpaceShipCrewRoster::RemoveCrewMember(int32 InNpcId)
{
	for (int32 CrewIdx = 0; CrewIdx < Crew.Num(); ++CrewIdx)
	{
		if (Crew[CrewIdx].NpcId == InNpcId)
		{
			const int32 StIdx = Crew[CrewIdx].AssignedStationIndex;
			if (Stations.IsValidIndex(StIdx) && Stations[StIdx].AssignedNpcId == InNpcId)
			{
				Stations[StIdx].AssignedNpcId = INDEX_NONE;
			}
			Crew.RemoveAt(CrewIdx);
			return true;
		}
	}
	return false;
}

void FSpaceShipCrewRoster::SetShipWorldTransformCm(const FTransform& InTransformCm)
{
	ShipWorldTransformCm = InTransformCm;
	RefreshCrewWorldTargets();
}

void FSpaceShipCrewRoster::ClearAllAssignments()
{
	for (FSpaceShipStationSlot& Slot : Stations)
	{
		Slot.AssignedNpcId = INDEX_NONE;
	}
	for (FSpaceShipCrewMember& Member : Crew)
	{
		Member.AssignedStationIndex = INDEX_NONE;
		Member.AssignedStationName = NAME_None;
		Member.ActiveSlotKind = NAME_None;
		Member.bIsSeated = false;
	}
}

int32 FSpaceShipCrewRoster::FindBestFreeStation(
	ESpaceShipCrewDuty InDesiredDuty,
	const TArray<ESpaceShipCrewDuty>& InFallbackDuties) const
{
	for (int32 StIdx = 0; StIdx < Stations.Num(); ++StIdx)
	{
		const FSpaceShipStationSlot& Slot = Stations[StIdx];
		if (Slot.AssignedNpcId != INDEX_NONE)
		{
			continue;
		}
		if (bPlayerAtHelm && Slot.bIsPilotHelm)
		{
			continue;
		}
		if (Slot.DutyCategory == InDesiredDuty)
		{
			return StIdx;
		}
	}

	for (const ESpaceShipCrewDuty FallbackDuty : InFallbackDuties)
	{
		for (int32 StIdx = 0; StIdx < Stations.Num(); ++StIdx)
		{
			const FSpaceShipStationSlot& Slot = Stations[StIdx];
			if (Slot.AssignedNpcId != INDEX_NONE)
			{
				continue;
			}
			if (bPlayerAtHelm && Slot.bIsPilotHelm)
			{
				continue;
			}
			if (Slot.DutyCategory == FallbackDuty)
			{
				return StIdx;
			}
		}
	}

	return INDEX_NONE;
}

int32 FSpaceShipCrewRoster::AssignCrew(double InLocalSolarHour)
{
	ClearAllAssignments();
	const double WrappedHour = FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(InLocalSolarHour);

	int32 AssignedCount = 0;

	for (int32 CrewIdx = 0; CrewIdx < Crew.Num(); ++CrewIdx)
	{
		FSpaceShipCrewMember& Member = Crew[CrewIdx];
		const double EffHour = FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(
			WrappedHour + static_cast<double>(Member.WatchOffsetHours));
		const bool bNightRestWindow = IsHourInBlock(EffHour, 22.5f, 5.5f);

		ESpaceShipCrewDuty TargetDuty = Member.PrimaryDuty;
		TArray<ESpaceShipCrewDuty> Fallbacks;

		switch (OperationalMode)
		{
		case ESpaceShipOperationalMode::CombatStations:
			Member.bOnDutyWatch = true;
			if (Member.PrimaryDuty == ESpaceShipCrewDuty::OffDutyBunkRest
				|| Member.PrimaryDuty == ESpaceShipCrewDuty::CargoDeckLoader)
			{
				TargetDuty = ESpaceShipCrewDuty::CopilotWeapons;
			}
			Fallbacks = {
				ESpaceShipCrewDuty::CopilotWeapons,
				ESpaceShipCrewDuty::FlightEngineer,
				ESpaceShipCrewDuty::Pilot,
				ESpaceShipCrewDuty::PreflightDeckCheck
			};
			break;

		case ESpaceShipOperationalMode::PreflightLaunch:
			Member.bOnDutyWatch = true;
			if (Member.PrimaryDuty == ESpaceShipCrewDuty::OffDutyBunkRest)
			{
				TargetDuty = ESpaceShipCrewDuty::PreflightDeckCheck;
			}
			Fallbacks = {
				ESpaceShipCrewDuty::PreflightDeckCheck,
				ESpaceShipCrewDuty::FlightEngineer,
				ESpaceShipCrewDuty::CopilotWeapons,
				ESpaceShipCrewDuty::CargoDeckLoader
			};
			break;

		case ESpaceShipOperationalMode::InFlightCruise:
			if (Member.PrimaryDuty == ESpaceShipCrewDuty::OffDutyBunkRest
				|| (Member.PrimaryDuty == ESpaceShipCrewDuty::CargoDeckLoader && bNightRestWindow))
			{
				Member.bOnDutyWatch = false;
				TargetDuty = ESpaceShipCrewDuty::OffDutyBunkRest;
				Fallbacks = { ESpaceShipCrewDuty::PreflightDeckCheck, ESpaceShipCrewDuty::FlightEngineer };
			}
			else
			{
				Member.bOnDutyWatch = true;
				Fallbacks = {
					ESpaceShipCrewDuty::CopilotWeapons,
					ESpaceShipCrewDuty::FlightEngineer,
					ESpaceShipCrewDuty::PreflightDeckCheck,
					ESpaceShipCrewDuty::OffDutyBunkRest
				};
			}
			break;

		case ESpaceShipOperationalMode::DockedAtPad:
		default:
			if (Member.PrimaryDuty == ESpaceShipCrewDuty::OffDutyBunkRest || bNightRestWindow)
			{
				Member.bOnDutyWatch = false;
				TargetDuty = ESpaceShipCrewDuty::OffDutyBunkRest;
				Fallbacks = {
					ESpaceShipCrewDuty::PreflightDeckCheck,
					ESpaceShipCrewDuty::CargoDeckLoader,
					ESpaceShipCrewDuty::FlightEngineer
				};
			}
			else if (Member.PrimaryDuty == ESpaceShipCrewDuty::Pilot)
			{
				// Docked pilot runs preflight checks or sits at helm if not occupied by player
				Member.bOnDutyWatch = true;
				TargetDuty = bPlayerAtHelm ? ESpaceShipCrewDuty::PreflightDeckCheck : ESpaceShipCrewDuty::Pilot;
				Fallbacks = {
					ESpaceShipCrewDuty::PreflightDeckCheck,
					ESpaceShipCrewDuty::CopilotWeapons,
					ESpaceShipCrewDuty::FlightEngineer
				};
			}
			else if (Member.PrimaryDuty == ESpaceShipCrewDuty::CargoDeckLoader)
			{
				Member.bOnDutyWatch = true;
				TargetDuty = ESpaceShipCrewDuty::CargoDeckLoader;
				Fallbacks = {
					ESpaceShipCrewDuty::PreflightDeckCheck,
					ESpaceShipCrewDuty::FlightEngineer,
					ESpaceShipCrewDuty::OffDutyBunkRest
				};
			}
			else
			{
				Member.bOnDutyWatch = true;
				Fallbacks = {
					ESpaceShipCrewDuty::PreflightDeckCheck,
					ESpaceShipCrewDuty::CargoDeckLoader,
					ESpaceShipCrewDuty::FlightEngineer,
					ESpaceShipCrewDuty::CopilotWeapons,
					ESpaceShipCrewDuty::OffDutyBunkRest
				};
			}
			break;
		}

		const int32 PickedStationIdx = FindBestFreeStation(TargetDuty, Fallbacks);
		if (PickedStationIdx != INDEX_NONE)
		{
			Stations[PickedStationIdx].AssignedNpcId = Member.NpcId;
			Member.AssignedStationIndex = PickedStationIdx;
			Member.AssignedStationName = Stations[PickedStationIdx].StationName;
			Member.ActiveDuty = Stations[PickedStationIdx].DutyCategory;
			Member.ActiveSlotKind = Stations[PickedStationIdx].CanonicalSlotKind;
			Member.bIsSeated = Stations[PickedStationIdx].bIsSeated;
			++AssignedCount;
		}
		else
		{
			Member.AssignedStationIndex = INDEX_NONE;
			Member.AssignedStationName = NAME_None;
			Member.ActiveDuty = TargetDuty;
			Member.ActiveSlotKind = SpaceNpcSlotIds::StandConsoleOperate();
			Member.bIsSeated = false;
		}
	}

	RefreshCrewWorldTargets();
	return AssignedCount;
}

void FSpaceShipCrewRoster::RefreshCrewWorldTargets()
{
	for (FSpaceShipCrewMember& Member : Crew)
	{
		if (Stations.IsValidIndex(Member.AssignedStationIndex))
		{
			const FSpaceShipStationSlot& Slot = Stations[Member.AssignedStationIndex];
			Member.TargetSeatWorldCm = ShipWorldTransformCm.TransformPosition(Slot.SeatLocalM * static_cast<double>(MetersToCm));
			Member.TargetStandWorldCm = ShipWorldTransformCm.TransformPosition(Slot.StandLocalM * static_cast<double>(MetersToCm));
			Member.FacingWorld = ShipWorldTransformCm.TransformVectorNoScale(Slot.FacingLocal).GetSafeNormal(1e-4f, FVector::ForwardVector);
		}
		else
		{
			Member.TargetSeatWorldCm = ShipWorldTransformCm.GetLocation();
			Member.TargetStandWorldCm = ShipWorldTransformCm.GetLocation();
			Member.FacingWorld = ShipWorldTransformCm.GetUnitAxis(EAxis::X);
		}
	}
}

bool FSpaceShipCrewRoster::VerifyZeroDoubleBooking() const
{
	TSet<int32> SeenNpcIds;
	TSet<int32> SeenStationIndices;

	for (int32 StIdx = 0; StIdx < Stations.Num(); ++StIdx)
	{
		const int32 OccupantId = Stations[StIdx].AssignedNpcId;
		if (OccupantId == INDEX_NONE)
		{
			continue;
		}
		if (SeenNpcIds.Contains(OccupantId))
		{
			return false;
		}
		SeenNpcIds.Add(OccupantId);
	}

	for (const FSpaceShipCrewMember& Member : Crew)
	{
		if (Member.AssignedStationIndex == INDEX_NONE)
		{
			continue;
		}
		if (!Stations.IsValidIndex(Member.AssignedStationIndex))
		{
			return false;
		}
		if (SeenStationIndices.Contains(Member.AssignedStationIndex))
		{
			return false;
		}
		if (Stations[Member.AssignedStationIndex].AssignedNpcId != Member.NpcId)
		{
			return false;
		}
		SeenStationIndices.Add(Member.AssignedStationIndex);
	}

	return true;
}

const FSpaceShipCrewMember* FSpaceShipCrewRoster::FindCrewMember(int32 InNpcId) const
{
	for (const FSpaceShipCrewMember& Member : Crew)
	{
		if (Member.NpcId == InNpcId)
		{
			return &Member;
		}
	}
	return nullptr;
}

int32 FSpaceShipCrewRoster::OccupiedStationCount() const
{
	int32 Count = 0;
	for (const FSpaceShipStationSlot& Slot : Stations)
	{
		if (Slot.AssignedNpcId != INDEX_NONE)
		{
			++Count;
		}
	}
	return Count;
}

// =============================================================================
// FSpaceNpcLivingDirector
// =============================================================================

void FSpaceNpcLivingDirector::Reset()
{
	NpcRecords.Reset();
	SocialPairs.Reset();
	NpcIdToSocialSessionId.Reset();
	VendorSessions.Reset();
	NpcIdToVendorSessionId.Reset();
	CoverAnchors.Reset();
	SafeZones.Reset();
	ShipRosters.Reset();
	SimTimeSec = 0.0;
	LastLocalSolarHour = 12.0;
	NextSocialSessionId = 1;
	NextVendorSessionId = 1;
	NextCoverAnchorId = 1;
	NextSafeZoneId = 1;
}

FSpaceNpcDailyScheduleProfile FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
	int32 InNpcId,
	ESpaceNpcRole InCivilianRole,
	ESpaceLivingDutyRole InDutyRole,
	FName InAssignedShipId)
{
	FSpaceNpcDailyScheduleProfile Profile;
	Profile.NpcId = InNpcId;
	Profile.CivilianRole = InCivilianRole;
	Profile.DutyRole = InDutyRole;
	Profile.Region = FSpaceNpcDailySchedule::GetRoleRegion(InCivilianRole);
	Profile.BaseProfile = FSpaceNpcDailySchedule::MakeProfile(InNpcId, InCivilianRole);
	Profile.SolarJitterHours = Profile.BaseProfile.Personality.ShiftOffsetHours;
	Profile.AssignedShipId = InAssignedShipId;
	Profile.bNightShiftWorker =
		(InDutyRole == ESpaceLivingDutyRole::SecurityPatrol
			&& (LivingSplitMix32(static_cast<uint32>(InNpcId) ^ 0x5A17u) & 1u) == 1u);

	const bool bIsKharis = (Profile.Region == ESpaceNpcRegion::MosKarran);

	// Block 1: Morning Commute / Cafe Breakfast (05:30 - 09:30)
	FSpaceDailyScheduleBlock MorningBlock;
	MorningBlock.Phase = ESpaceDailySchedulePhase::MorningCommuteCafe;
	MorningBlock.StartSolarHour = 5.5f;
	MorningBlock.EndSolarHour = 9.5f;
	MorningBlock.DefaultActivity = ESpaceNpcActivity::Commute;
	MorningBlock.DefaultOverlay = ESpaceLocomotionOverlay::BriskWalk;
	MorningBlock.TargetSpeedCmPerSec = 165.0f;
	MorningBlock.SuggestedHeldProp = FName(TEXT("prop_coffee_cup"));
	MorningBlock.bPrefersPairedSocial = true;
	MorningBlock.bAllowVendorCustomerLoop = true;
	MorningBlock.PreferredSlotKinds = bIsKharis
		? TArray<FName>{
			SpaceNpcSlotIds::SitFloorCushion(),
			SpaceNpcSlotIds::SitPlazaBench(),
			SpaceNpcSlotIds::StandVendorCounter(),
			SpaceNpcSlotIds::StandKioskBrowse(),
			SpaceNpcSlotIds::StandButtonPress()
		}
		: TArray<FName>{
			SpaceNpcSlotIds::SitDinerBooth(),
			SpaceNpcSlotIds::SitBarStoolHigh(),
			SpaceNpcSlotIds::SitTransitBench(),
			SpaceNpcSlotIds::StandElevatorRide(),
			SpaceNpcSlotIds::StandKioskBrowse(),
			SpaceNpcSlotIds::StandButtonPress()
		};
	MorningBlock.PreferredPropFamilies = bIsKharis
		? TArray<FName>{
			SpaceNpcSlotIds::FamilyFloorCushions(),
			SpaceNpcSlotIds::FamilyMarketStall(),
			SpaceNpcSlotIds::FamilyPlazaBench(),
			SpaceNpcSlotIds::FamilyHoloKiosk()
		}
		: TArray<FName>{
			SpaceNpcSlotIds::FamilyDinerBooth(),
			SpaceNpcSlotIds::FamilyBarCounter(),
			SpaceNpcSlotIds::FamilyTransitBench(),
			SpaceNpcSlotIds::FamilyTransitVehicle(),
			SpaceNpcSlotIds::FamilyElevatorCab(),
			SpaceNpcSlotIds::FamilyVendingKiosk(),
			SpaceNpcSlotIds::FamilyTicketKiosk()
		};

	// Block 2: Midday Work Shift (09:30 - 17:30)
	FSpaceDailyScheduleBlock WorkBlock;
	WorkBlock.Phase = ESpaceDailySchedulePhase::MiddayWorkShift;
	WorkBlock.StartSolarHour = 9.5f;
	WorkBlock.EndSolarHour = 17.5f;
	WorkBlock.DefaultActivity = ESpaceNpcActivity::Work;
	WorkBlock.DefaultOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	WorkBlock.TargetSpeedCmPerSec = 140.0f;

	switch (InDutyRole)
	{
	case ESpaceLivingDutyRole::Vendor:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::Work;
		WorkBlock.bAllowVendorCustomerLoop = true;
		WorkBlock.SuggestedHeldProp = FName(TEXT("prop_datapad"));
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::StandVendorCounter(),
			SpaceNpcSlotIds::StandConsoleOperate(),
			SpaceNpcSlotIds::StandCratePickupDrop()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyMarketStall(),
			SpaceNpcSlotIds::FamilyKitchenCounter(),
			SpaceNpcSlotIds::FamilyBarCounter(),
			SpaceNpcSlotIds::FamilyCargoCrate()
		};
		break;

	case ESpaceLivingDutyRole::HangarMechanic:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::Work;
		WorkBlock.DefaultOverlay = ESpaceLocomotionOverlay::OperateWallPanel;
		WorkBlock.SuggestedHeldProp = FName(TEXT("prop_wrench_tool"));
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::StandWorkbenchRepair(),
			SpaceNpcSlotIds::StandConsoleOperate(),
			SpaceNpcSlotIds::StandCratePickupDrop(),
			SpaceNpcSlotIds::StandButtonPress()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyWorkbench(),
			SpaceNpcSlotIds::FamilyConsolePanel(),
			SpaceNpcSlotIds::FamilyCargoCrate(),
			SpaceNpcSlotIds::FamilyDoorIntercom()
		};
		break;

	case ESpaceLivingDutyRole::SecurityPatrol:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::Patrol;
		WorkBlock.DefaultOverlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
		WorkBlock.TargetSpeedCmPerSec = 155.0f;
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::StandConsoleOperate(),
			SpaceNpcSlotIds::StandButtonPress(),
			SpaceNpcSlotIds::StandKioskBrowse()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyConsolePanel(),
			SpaceNpcSlotIds::FamilyDoorIntercom(),
			SpaceNpcSlotIds::FamilyCommBooth()
		};
		break;

	case ESpaceLivingDutyRole::ShipPilot:
	case ESpaceLivingDutyRole::ShipCopilotWeapons:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::Work;
		WorkBlock.DefaultOverlay = ESpaceLocomotionOverlay::SeatedPilotPrimary;
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::SitPilotHelm(),
			SpaceNpcSlotIds::StandConsoleOperate(),
			SpaceNpcSlotIds::StandButtonPress()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyConsolePanel(),
			SpaceNpcSlotIds::FamilyDoorIntercom()
		};
		break;

	case ESpaceLivingDutyRole::ShipFlightEngineer:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::Work;
		WorkBlock.DefaultOverlay = ESpaceLocomotionOverlay::SeatedEngineeringSecondary;
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::SitEngineeringChair(),
			SpaceNpcSlotIds::StandWorkbenchRepair(),
			SpaceNpcSlotIds::StandConsoleOperate()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyWorkbench(),
			SpaceNpcSlotIds::FamilyConsolePanel()
		};
		break;

	case ESpaceLivingDutyRole::ShipCargoLoader:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::CarryCargo;
		WorkBlock.DefaultOverlay = ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
		WorkBlock.TargetSpeedCmPerSec = 115.0f;
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::StandCratePickupDrop(),
			SpaceNpcSlotIds::StandButtonPress(),
			SpaceNpcSlotIds::StandWorkbenchRepair()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyCargoCrate(),
			SpaceNpcSlotIds::FamilyDoorIntercom(),
			SpaceNpcSlotIds::FamilyWorkbench()
		};
		break;

	case ESpaceLivingDutyRole::Customer:
		WorkBlock.DefaultActivity = ESpaceNpcActivity::BrowseShop;
		WorkBlock.bAllowVendorCustomerLoop = true;
		WorkBlock.bPrefersPairedSocial = true;
		WorkBlock.SuggestedHeldProp = FName(TEXT("prop_datapad"));
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::StandKioskBrowse(),
			SpaceNpcSlotIds::StandVendorCounter(),
			SpaceNpcSlotIds::SitPlazaBench(),
			SpaceNpcSlotIds::SitDinerBooth()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyHoloKiosk(),
			SpaceNpcSlotIds::FamilyMarketStall(),
			SpaceNpcSlotIds::FamilyVendingKiosk(),
			SpaceNpcSlotIds::FamilyPlazaBench()
		};
		break;

	case ESpaceLivingDutyRole::ShipOffDutyCrew:
	case ESpaceLivingDutyRole::Civilian:
	default:
		WorkBlock.SuggestedHeldProp = FName(TEXT("prop_datapad"));
		WorkBlock.bAllowVendorCustomerLoop = true;
		WorkBlock.PreferredSlotKinds = {
			SpaceNpcSlotIds::SitOfficeChair(),
			SpaceNpcSlotIds::StandConsoleOperate(),
			SpaceNpcSlotIds::StandWorkbenchRepair(),
			SpaceNpcSlotIds::StandCratePickupDrop(),
			SpaceNpcSlotIds::StandKioskBrowse(),
			SpaceNpcSlotIds::StandVendorCounter(),
			SpaceNpcSlotIds::StandButtonPress()
		};
		WorkBlock.PreferredPropFamilies = {
			SpaceNpcSlotIds::FamilyOfficeChair(),
			SpaceNpcSlotIds::FamilyWorkstationDesk(),
			SpaceNpcSlotIds::FamilyConferenceTable(),
			SpaceNpcSlotIds::FamilyConsolePanel(),
			SpaceNpcSlotIds::FamilyWorkbench(),
			SpaceNpcSlotIds::FamilyHoloKiosk(),
			SpaceNpcSlotIds::FamilyCommBooth()
		};
		break;
	}

	// Block 3: Evening Diner / Tea Lounge / Plaza Socialize (17:30 - 22:30)
	FSpaceDailyScheduleBlock EveningBlock;
	EveningBlock.Phase = ESpaceDailySchedulePhase::EveningSocialDiner;
	EveningBlock.StartSolarHour = 17.5f;
	EveningBlock.EndSolarHour = 22.5f;
	EveningBlock.DefaultActivity = ESpaceNpcActivity::Socialize;
	EveningBlock.DefaultOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	EveningBlock.TargetSpeedCmPerSec = 125.0f;
	EveningBlock.SuggestedHeldProp = bIsKharis ? FName(TEXT("prop_tin_mug")) : FName(TEXT("prop_drink_glass"));
	EveningBlock.bPrefersPairedSocial = true;
	EveningBlock.bAllowVendorCustomerLoop = true;
	EveningBlock.PreferredSlotKinds = bIsKharis
		? TArray<FName>{
			SpaceNpcSlotIds::SitFloorCushion(),
			SpaceNpcSlotIds::SitBarStoolHigh(),
			SpaceNpcSlotIds::SitPlazaBench(),
			SpaceNpcSlotIds::SitLoungeLow(),
			SpaceNpcSlotIds::StandVendorCounter()
		}
		: TArray<FName>{
			SpaceNpcSlotIds::SitDinerBooth(),
			SpaceNpcSlotIds::SitBarStoolHigh(),
			SpaceNpcSlotIds::SitPlazaBench(),
			SpaceNpcSlotIds::SitLoungeLow(),
			SpaceNpcSlotIds::StandKioskBrowse(),
			SpaceNpcSlotIds::StandVendorCounter()
		};
	EveningBlock.PreferredPropFamilies = bIsKharis
		? TArray<FName>{
			SpaceNpcSlotIds::FamilyFloorCushions(),
			SpaceNpcSlotIds::FamilyBarCounter(),
			SpaceNpcSlotIds::FamilyDiningTable(),
			SpaceNpcSlotIds::FamilyPlazaBench(),
			SpaceNpcSlotIds::FamilyLoungeSeating()
		}
		: TArray<FName>{
			SpaceNpcSlotIds::FamilyDinerBooth(),
			SpaceNpcSlotIds::FamilyDiningTable(),
			SpaceNpcSlotIds::FamilyBarCounter(),
			SpaceNpcSlotIds::FamilyPlazaBench(),
			SpaceNpcSlotIds::FamilyLoungeSeating(),
			SpaceNpcSlotIds::FamilyMarketStall()
		};

	// Block 4: Night Rest / Bunk Sleep (22:30 - 05:30)
	FSpaceDailyScheduleBlock NightBlock;
	NightBlock.Phase = ESpaceDailySchedulePhase::NightRestBunk;
	NightBlock.StartSolarHour = 22.5f;
	NightBlock.EndSolarHour = 5.5f;
	NightBlock.DefaultActivity = Profile.bNightShiftWorker ? ESpaceNpcActivity::Patrol : ESpaceNpcActivity::SitRest;
	NightBlock.DefaultOverlay = Profile.bNightShiftWorker
		? ESpaceLocomotionOverlay::ArmedPatrolRifleLow
		: ESpaceLocomotionOverlay::RelaxedWalk;
	NightBlock.TargetSpeedCmPerSec = Profile.bNightShiftWorker ? 145.0f : 110.0f;
	NightBlock.bOvernightRest = !Profile.bNightShiftWorker;
	NightBlock.bPrefersPairedSocial = false;
	NightBlock.PreferredSlotKinds = Profile.bNightShiftWorker
		? TArray<FName>{
			SpaceNpcSlotIds::StandConsoleOperate(),
			SpaceNpcSlotIds::StandButtonPress(),
			SpaceNpcSlotIds::SitPlazaBench()
		}
		: TArray<FName>{
			SpaceNpcSlotIds::LieBunkSleep(),
			SpaceNpcSlotIds::SitLoungeLow(),
			SpaceNpcSlotIds::SitFloorCushion()
		};
	NightBlock.PreferredPropFamilies = Profile.bNightShiftWorker
		? TArray<FName>{
			SpaceNpcSlotIds::FamilyConsolePanel(),
			SpaceNpcSlotIds::FamilyDoorIntercom(),
			SpaceNpcSlotIds::FamilyPlazaBench()
		}
		: TArray<FName>{
			SpaceNpcSlotIds::FamilyCrewBunk(),
			SpaceNpcSlotIds::FamilyMedbayBed(),
			SpaceNpcSlotIds::FamilyLoungeSeating()
		};

	Profile.Blocks.Reserve(4);
	Profile.Blocks.Add(MoveTemp(MorningBlock));
	Profile.Blocks.Add(MoveTemp(WorkBlock));
	Profile.Blocks.Add(MoveTemp(EveningBlock));
	Profile.Blocks.Add(MoveTemp(NightBlock));
	return Profile;
}

FSpaceNpcScheduleBlockEval FSpaceNpcLivingDirector::EvaluateScheduleBlock(
	const FSpaceNpcDailyScheduleProfile& InProfile,
	double InLocalSolarHour) const
{
	FSpaceNpcScheduleBlockEval Eval;
	Eval.NpcId = InProfile.NpcId;
	Eval.RawSolarHour = FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(InLocalSolarHour);
	Eval.EffectiveSolarHour = FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(
		Eval.RawSolarHour + static_cast<double>(InProfile.SolarJitterHours));

	CircadianSchedule.EvaluateNpc(InProfile.BaseProfile, Eval.RawSolarHour, Eval.CircadianDecision);

	int32 MatchedIdx = 0;
	for (int32 BlockIdx = 0; BlockIdx < InProfile.Blocks.Num(); ++BlockIdx)
	{
		const FSpaceDailyScheduleBlock& CandidateBlock = InProfile.Blocks[BlockIdx];
		if (IsHourInBlock(Eval.EffectiveSolarHour, CandidateBlock.StartSolarHour, CandidateBlock.EndSolarHour))
		{
			MatchedIdx = BlockIdx;
			break;
		}
	}

	if (InProfile.Blocks.IsValidIndex(MatchedIdx))
	{
		const FSpaceDailyScheduleBlock& ActiveBlock = InProfile.Blocks[MatchedIdx];
		const int32 NextIdx = (MatchedIdx + 1) % InProfile.Blocks.Num();
		const FSpaceDailyScheduleBlock& FollowingBlock = InProfile.Blocks[NextIdx];

		const float DurationH = ComputeBlockDurationHours(ActiveBlock.StartSolarHour, ActiveBlock.EndSolarHour);
		const float ElapsedH = ComputeHoursIntoBlock(
			Eval.EffectiveSolarHour,
			ActiveBlock.StartSolarHour,
			ActiveBlock.EndSolarHour);
		const float RemainingH = FMath::Max(0.0f, DurationH - ElapsedH);

		Eval.ActivePhase = ActiveBlock.Phase;
		Eval.NextPhase = FollowingBlock.Phase;
		Eval.PhaseProgress01 = FMath::Clamp(ElapsedH / DurationH, 0.0f, 1.0f);

		// Smooth ramp near block boundaries over BlockTransitionWindowHours (15 min)
		const float EdgeDistH = FMath::Min(ElapsedH, RemainingH);
		Eval.PhaseBlendAlpha = FMath::SmoothStep(0.0f, BlockTransitionWindowHours, EdgeDistH);

		Eval.Activity = ActiveBlock.DefaultActivity;
		Eval.SuggestedOverlay = ActiveBlock.DefaultOverlay;
		Eval.TargetSpeedCmPerSec = ActiveBlock.TargetSpeedCmPerSec;
		Eval.SuggestedHeldProp = ActiveBlock.SuggestedHeldProp;
		Eval.bPrefersPairedSocial = ActiveBlock.bPrefersPairedSocial;
		Eval.bAllowVendorCustomerLoop = ActiveBlock.bAllowVendorCustomerLoop;
		Eval.bOvernightRest = ActiveBlock.bOvernightRest;
		Eval.PreferredSlotKinds = ActiveBlock.PreferredSlotKinds;
		Eval.PreferredPropFamilies = ActiveBlock.PreferredPropFamilies;
		Eval.PreferredSlotKindMask = SlotKindMaskFromNames(Eval.PreferredSlotKinds);
	}
	else
	{
		Eval.ActivePhase = ESpaceDailySchedulePhase::MiddayWorkShift;
		Eval.NextPhase = ESpaceDailySchedulePhase::EveningSocialDiner;
		Eval.Activity = Eval.CircadianDecision.Activity;
		Eval.SuggestedOverlay = Eval.CircadianDecision.SuggestedOverlay;
		Eval.TargetSpeedCmPerSec = Eval.CircadianDecision.TargetSpeedCmPerSec;
		Eval.PreferredSlotKinds = Eval.CircadianDecision.PreferredSlotKinds;
		Eval.PreferredPropFamilies = Eval.CircadianDecision.PreferredPropFamilies;
		Eval.PreferredSlotKindMask = SlotKindMaskFromNames(Eval.PreferredSlotKinds);
	}

	return Eval;
}

void FSpaceNpcLivingDirector::RegisterNpc(
	const FSpaceNpcDailyScheduleProfile& InProfile,
	const FSpaceLivingNpcRuntimePose& InInitialPose)
{
	if (InProfile.NpcId == INDEX_NONE)
	{
		return;
	}

	FNpcRecord& Rec = NpcRecords.FindOrAdd(InProfile.NpcId);
	Rec.Profile = InProfile;
	Rec.Pose = InInitialPose;
	Rec.AlertRecord.NpcId = InProfile.NpcId;
	Rec.CachedOutput.Schedule = EvaluateScheduleBlock(Rec.Profile, LastLocalSolarHour);
	Rec.ScheduleDueSec = SimTimeSec + .22 * LivingHashUnit01(static_cast<uint32>(InProfile.NpcId));
}

bool FSpaceNpcLivingDirector::UnregisterNpc(int32 InNpcId)
{
	if (!NpcRecords.Contains(InNpcId))
	{
		return false;
	}
	CancelSocialAndVendorForNpc(InNpcId, false);
	NpcRecords.Remove(InNpcId);
	return true;
}

bool FSpaceNpcLivingDirector::UpdateNpcPose(int32 InNpcId, const FSpaceLivingNpcRuntimePose& InPose)
{
	FNpcRecord* Rec = NpcRecords.Find(InNpcId);
	if (Rec == nullptr)
	{
		return false;
	}
	Rec->Pose = InPose;
	return true;
}

int32 FSpaceNpcLivingDirector::RegisterCoverAnchor(
	const FVector& InWorldLocationCm,
	const FVector& InCoverNormalWorld,
	FName InSourceSlotKind,
	bool bInLowCoverCrouch)
{
	FSpaceCoverRefugeAnchor Anchor;
	Anchor.AnchorId = NextCoverAnchorId++;
	Anchor.WorldLocationCm = InWorldLocationCm;
	Anchor.CoverNormalWorld = InCoverNormalWorld.GetSafeNormal(1e-4f, FVector::ForwardVector);
	Anchor.SourceSlotKind = InSourceSlotKind;
	Anchor.bLowCoverCrouch = bInLowCoverCrouch;
	CoverAnchors.Add(Anchor);
	return Anchor.AnchorId;
}

int32 FSpaceNpcLivingDirector::RegisterSafeZone(
	FName InLabel,
	const FVector& InWorldLocationCm,
	float InSafeRadiusCm)
{
	FSpaceSafeZoneAnchor Zone;
	Zone.SafeZoneId = NextSafeZoneId++;
	Zone.Label = InLabel;
	Zone.WorldLocationCm = InWorldLocationCm;
	Zone.SafeRadiusCm = FMath::Max(100.0f, InSafeRadiusCm);
	SafeZones.Add(Zone);
	return Zone.SafeZoneId;
}

bool FSpaceNpcLivingDirector::IsNpcEligibleForSocialPair(const FNpcRecord& InRecord) const
{
	if (InRecord.AlertRecord.State != ESpaceCivilianAlertState::Calm)
	{
		return false;
	}
	if (InRecord.CachedOutput.Schedule.bOvernightRest)
	{
		return false;
	}
	if (!InRecord.Pose.bIsIdleOrSocializing)
	{
		return false;
	}
	if (NpcIdToSocialSessionId.Contains(InRecord.Profile.NpcId)
		|| NpcIdToVendorSessionId.Contains(InRecord.Profile.NpcId))
	{
		return false;
	}
	if (SimTimeSec < InRecord.SocialCooldownUntilSec)
	{
		return false;
	}
	return true;
}

int32 FSpaceNpcLivingDirector::TryStartSocialPair(
	int32 InNpcAId,
	int32 InNpcBId,
	ESpaceConversationMood InMood,
	FName InAnchorSlotKind,
	bool bInSeated)
{
	if (InNpcAId == INDEX_NONE || InNpcBId == INDEX_NONE || InNpcAId == InNpcBId)
	{
		return INDEX_NONE;
	}

	const FNpcRecord* RecA = NpcRecords.Find(InNpcAId);
	const FNpcRecord* RecB = NpcRecords.Find(InNpcBId);
	if (RecA == nullptr || RecB == nullptr)
	{
		return INDEX_NONE;
	}
	if (!IsNpcEligibleForSocialPair(*RecA) || !IsNpcEligibleForSocialPair(*RecB))
	{
		return INDEX_NONE;
	}

	const FVector SafeUp = RecA->Pose.PlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
	const FVector DeltaCm = RecB->Pose.WorldLocationCm - RecA->Pose.WorldLocationCm;
	const FVector TangentDeltaCm = DeltaCm - SafeUp * FVector::DotProduct(DeltaCm, SafeUp);
	const float DistM = static_cast<float>(TangentDeltaCm.Size()) * CmToMeters;

	if (DistM < FSpaceSocialPairSession::MinPairDistanceM
		|| DistM > FSpaceSocialPairSession::MaxPairDistanceM)
	{
		return INDEX_NONE;
	}

	const uint32 SessionSeed = LivingSplitMix32(
		static_cast<uint32>(InNpcAId * 73856093) ^ static_cast<uint32>(InNpcBId * 19349663) ^ static_cast<uint32>(NextSocialSessionId));

	FSpaceSocialPairSession Session;
	Session.SessionId = NextSocialSessionId++;
	Session.NpcAId = InNpcAId;
	Session.NpcBId = InNpcBId;
	Session.Mood = InMood;
	Session.AnchorSlotKind = (InAnchorSlotKind != NAME_None) ? InAnchorSlotKind : RecA->Pose.CurrentSlotKind;
	Session.bSeated = bInSeated || RecA->Pose.bIsSeated || RecB->Pose.bIsSeated;
	Session.NpcALocationCm = RecA->Pose.WorldLocationCm;
	Session.NpcBLocationCm = RecB->Pose.WorldLocationCm;
	Session.PlanetUpWorld = SafeUp;
	Session.SeparationDistanceM = DistM;
	Session.DeterministicSeed = SessionSeed;
	Session.ActiveSpeakerIndex = static_cast<int32>(SessionSeed & 1u);
	Session.TurnDurationSec = FMath::Lerp(
		FSpaceSocialPairSession::MinTurnDurationSec,
		FSpaceSocialPairSession::MaxTurnDurationSec,
		LivingHashUnit01(SessionSeed ^ 0x1357u));
	Session.SessionDurationSec = FMath::Lerp(
		FSpaceSocialPairSession::MinSessionDurationSec,
		FSpaceSocialPairSession::MaxSessionDurationSec,
		LivingHashUnit01(SessionSeed ^ 0x2468u));
	Session.RefreshOutputs();

	NpcIdToSocialSessionId.Add(InNpcAId, Session.SessionId);
	NpcIdToSocialSessionId.Add(InNpcBId, Session.SessionId);
	SocialPairs.Add(Session);
	return Session.SessionId;
}

int32 FSpaceNpcLivingDirector::AutoPairSocialConversations()
{
	TArray<int32> EligibleIds;
	EligibleIds.Reserve(NpcRecords.Num());
	for (const TPair<int32, FNpcRecord>& Entry : NpcRecords)
	{
		if (IsNpcEligibleForSocialPair(Entry.Value))
		{
			EligibleIds.Add(Entry.Key);
		}
	}
	EligibleIds.Sort();

	int32 CreatedCount = 0;
	for (int32 FirstIdx = 0; FirstIdx < EligibleIds.Num(); ++FirstIdx)
	{
		const int32 IdA = EligibleIds[FirstIdx];
		if (NpcIdToSocialSessionId.Contains(IdA))
		{
			continue;
		}
		const FNpcRecord* RecA = NpcRecords.Find(IdA);
		if (RecA == nullptr)
		{
			continue;
		}

		int32 BestPartnerId = INDEX_NONE;
		float BestDistM = FSpaceSocialPairSession::MaxPairDistanceM + 1.0f;

		for (int32 SecondIdx = FirstIdx + 1; SecondIdx < EligibleIds.Num(); ++SecondIdx)
		{
			const int32 IdB = EligibleIds[SecondIdx];
			if (NpcIdToSocialSessionId.Contains(IdB))
			{
				continue;
			}
			const FNpcRecord* RecB = NpcRecords.Find(IdB);
			if (RecB == nullptr)
			{
				continue;
			}

			const FVector SafeUp = RecA->Pose.PlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
			const FVector DeltaCm = RecB->Pose.WorldLocationCm - RecA->Pose.WorldLocationCm;
			const FVector TangentDeltaCm = DeltaCm - SafeUp * FVector::DotProduct(DeltaCm, SafeUp);
			const float DistM = static_cast<float>(TangentDeltaCm.Size()) * CmToMeters;

			if (DistM >= FSpaceSocialPairSession::MinPairDistanceM
				&& DistM <= FSpaceSocialPairSession::MaxPairDistanceM
				&& DistM < BestDistM)
			{
				BestDistM = DistM;
				BestPartnerId = IdB;
			}
		}

		if (BestPartnerId != INDEX_NONE)
		{
			const ESpaceConversationMood Mood = RecA->Profile.BaseProfile.Personality.BaselineMood;
			if (TryStartSocialPair(IdA, BestPartnerId, Mood, RecA->Pose.CurrentSlotKind, RecA->Pose.bIsSeated) != INDEX_NONE)
			{
				++CreatedCount;
			}
		}
	}

	return CreatedCount;
}

bool FSpaceNpcLivingDirector::EndSocialPair(int32 InSessionId)
{
	for (int32 PairIdx = 0; PairIdx < SocialPairs.Num(); ++PairIdx)
	{
		if (SocialPairs[PairIdx].SessionId == InSessionId)
		{
			const int32 IdA = SocialPairs[PairIdx].NpcAId;
			const int32 IdB = SocialPairs[PairIdx].NpcBId;
			NpcIdToSocialSessionId.Remove(IdA);
			NpcIdToSocialSessionId.Remove(IdB);
			if (FNpcRecord* RecA = NpcRecords.Find(IdA))
			{
				RecA->SocialCooldownUntilSec = SimTimeSec + static_cast<double>(DefaultSocialPairCooldownSec);
			}
			if (FNpcRecord* RecB = NpcRecords.Find(IdB))
			{
				RecB->SocialCooldownUntilSec = SimTimeSec + static_cast<double>(DefaultSocialPairCooldownSec);
			}
			SocialPairs.RemoveAtSwap(PairIdx);
			return true;
		}
	}
	return false;
}

const FSpaceSocialPairSession* FSpaceNpcLivingDirector::FindSocialPairForNpc(int32 InNpcId) const
{
	const int32* SessionIdPtr = NpcIdToSocialSessionId.Find(InNpcId);
	if (SessionIdPtr == nullptr)
	{
		return nullptr;
	}
	const int32 TargetSessionId = *SessionIdPtr;
	for (const FSpaceSocialPairSession& Session : SocialPairs)
	{
		if (Session.SessionId == TargetSessionId)
		{
			return &Session;
		}
	}
	return nullptr;
}

int32 FSpaceNpcLivingDirector::TryStartVendorCustomerLoop(
	int32 InVendorNpcId,
	int32 InCustomerNpcId,
	FName InCounterSlotKind)
{
	if (InVendorNpcId == INDEX_NONE || InCustomerNpcId == INDEX_NONE || InVendorNpcId == InCustomerNpcId)
	{
		return INDEX_NONE;
	}

	const FNpcRecord* VendorRec = NpcRecords.Find(InVendorNpcId);
	const FNpcRecord* CustomerRec = NpcRecords.Find(InCustomerNpcId);
	if (VendorRec == nullptr || CustomerRec == nullptr)
	{
		return INDEX_NONE;
	}
	if (VendorRec->AlertRecord.State != ESpaceCivilianAlertState::Calm
		|| CustomerRec->AlertRecord.State != ESpaceCivilianAlertState::Calm)
	{
		return INDEX_NONE;
	}
	if (NpcIdToVendorSessionId.Contains(InVendorNpcId) || NpcIdToVendorSessionId.Contains(InCustomerNpcId))
	{
		return INDEX_NONE;
	}
	if (SimTimeSec < CustomerRec->VendorCooldownUntilSec)
	{
		return INDEX_NONE;
	}

	const float DistM = static_cast<float>(
		FVector::Dist(VendorRec->Pose.WorldLocationCm, CustomerRec->Pose.WorldLocationCm)) * CmToMeters;
	if (DistM < FSpaceVendorCustomerSession::MinInteractionDistM
		|| DistM > FSpaceVendorCustomerSession::MaxInteractionDistM)
	{
		return INDEX_NONE;
	}

	// Cancel casual social chatter for either participant entering a counter transaction
	CancelSocialAndVendorForNpc(InVendorNpcId, false);
	CancelSocialAndVendorForNpc(InCustomerNpcId, false);

	FSpaceVendorCustomerSession NewSession;
	NewSession.SessionId = NextVendorSessionId++;
	NewSession.VendorNpcId = InVendorNpcId;
	NewSession.CustomerNpcId = InCustomerNpcId;
	NewSession.CounterSlotKind = (InCounterSlotKind != NAME_None)
		? InCounterSlotKind
		: SpaceNpcSlotIds::StandVendorCounter();
	NewSession.Phase = ESpaceVendorLoopPhase::Approaching;

	PopulateSocialCueForParticipant(
		NewSession.VendorCue,
		InVendorNpcId,
		InCustomerNpcId,
		VendorRec->Pose.WorldLocationCm,
		CustomerRec->Pose.WorldLocationCm,
		VendorRec->Pose.PlanetUpWorld,
		NewSession.CounterSlotKind,
		true,
		ESpaceSocialTurnPhase::Talking,
		ESpaceConversationMood::Cheerful,
		0.0f,
		static_cast<uint32>(NewSession.SessionId));

	PopulateSocialCueForParticipant(
		NewSession.CustomerCue,
		InCustomerNpcId,
		InVendorNpcId,
		CustomerRec->Pose.WorldLocationCm,
		VendorRec->Pose.WorldLocationCm,
		CustomerRec->Pose.PlanetUpWorld,
		NewSession.CounterSlotKind,
		false,
		ESpaceSocialTurnPhase::Listening,
		ESpaceConversationMood::Neutral,
		0.0f,
		static_cast<uint32>(NewSession.SessionId + 17));

	NpcIdToVendorSessionId.Add(InVendorNpcId, NewSession.SessionId);
	NpcIdToVendorSessionId.Add(InCustomerNpcId, NewSession.SessionId);
	VendorSessions.Add(NewSession);
	return NewSession.SessionId;
}

int32 FSpaceNpcLivingDirector::AutoPairVendorCustomerLoops()
{
	TArray<int32> VendorIds;
	TArray<int32> CustomerIds;

	for (const TPair<int32, FNpcRecord>& Entry : NpcRecords)
	{
		const FNpcRecord& Rec = Entry.Value;
		if (Rec.AlertRecord.State != ESpaceCivilianAlertState::Calm || Rec.CachedOutput.Schedule.bOvernightRest)
		{
			continue;
		}
		if (NpcIdToVendorSessionId.Contains(Entry.Key))
		{
			continue;
		}
		if (Rec.Profile.DutyRole == ESpaceLivingDutyRole::Vendor || Rec.Pose.bAtVendorCounter)
		{
			VendorIds.Add(Entry.Key);
		}
		else if ((Rec.Profile.DutyRole == ESpaceLivingDutyRole::Customer || Rec.CachedOutput.Schedule.bAllowVendorCustomerLoop)
			&& SimTimeSec >= Rec.VendorCooldownUntilSec)
		{
			CustomerIds.Add(Entry.Key);
		}
	}

	VendorIds.Sort();
	CustomerIds.Sort();

	int32 PairedCount = 0;
	for (const int32 VendorId : VendorIds)
	{
		const FNpcRecord* VendorRec = NpcRecords.Find(VendorId);
		if (VendorRec == nullptr)
		{
			continue;
		}
		for (const int32 CustomerId : CustomerIds)
		{
			if (NpcIdToVendorSessionId.Contains(CustomerId))
			{
				continue;
			}
			const FNpcRecord* CustomerRec = NpcRecords.Find(CustomerId);
			if (CustomerRec == nullptr)
			{
				continue;
			}
			const float DistM = static_cast<float>(
				FVector::Dist(VendorRec->Pose.WorldLocationCm, CustomerRec->Pose.WorldLocationCm)) * CmToMeters;
			if (DistM >= FSpaceVendorCustomerSession::MinInteractionDistM
				&& DistM <= FSpaceVendorCustomerSession::MaxInteractionDistM)
			{
				if (TryStartVendorCustomerLoop(VendorId, CustomerId, VendorRec->Pose.CurrentSlotKind) != INDEX_NONE)
				{
					++PairedCount;
					break;
				}
			}
		}
	}
	return PairedCount;
}

FSpaceShipCrewRoster& FSpaceNpcLivingDirector::RegisterShipRoster(const FSpaceShipCrewRoster& InRoster)
{
	return ShipRosters.Add(InRoster.GetShipId(), InRoster);
}

FSpaceShipCrewRoster* FSpaceNpcLivingDirector::FindShipRoster(FName InShipId)
{
	return ShipRosters.Find(InShipId);
}

const FSpaceShipCrewRoster* FSpaceNpcLivingDirector::FindShipRoster(FName InShipId) const
{
	return ShipRosters.Find(InShipId);
}

bool FSpaceNpcLivingDirector::UnregisterShipRoster(FName InShipId)
{
	return ShipRosters.Remove(InShipId) > 0;
}

void FSpaceNpcLivingDirector::CancelSocialAndVendorForNpc(int32 InNpcId, bool bInApplyCooldown)
{
	if (const int32* SocialIdPtr = NpcIdToSocialSessionId.Find(InNpcId))
	{
		const int32 TargetSocialId = *SocialIdPtr;
		for (int32 PairIdx = 0; PairIdx < SocialPairs.Num(); ++PairIdx)
		{
			if (SocialPairs[PairIdx].SessionId == TargetSocialId)
			{
				const int32 IdA = SocialPairs[PairIdx].NpcAId;
				const int32 IdB = SocialPairs[PairIdx].NpcBId;
				NpcIdToSocialSessionId.Remove(IdA);
				NpcIdToSocialSessionId.Remove(IdB);
				if (bInApplyCooldown)
				{
					if (FNpcRecord* RecA = NpcRecords.Find(IdA))
					{
						RecA->SocialCooldownUntilSec = SimTimeSec + static_cast<double>(DefaultSocialPairCooldownSec);
					}
					if (FNpcRecord* RecB = NpcRecords.Find(IdB))
					{
						RecB->SocialCooldownUntilSec = SimTimeSec + static_cast<double>(DefaultSocialPairCooldownSec);
					}
				}
				SocialPairs.RemoveAtSwap(PairIdx);
				break;
			}
		}
	}

	if (const int32* VendorIdPtr = NpcIdToVendorSessionId.Find(InNpcId))
	{
		const int32 TargetVendorId = *VendorIdPtr;
		for (int32 SessIdx = 0; SessIdx < VendorSessions.Num(); ++SessIdx)
		{
			if (VendorSessions[SessIdx].SessionId == TargetVendorId)
			{
				const int32 VendorNpc = VendorSessions[SessIdx].VendorNpcId;
				const int32 CustNpc = VendorSessions[SessIdx].CustomerNpcId;
				NpcIdToVendorSessionId.Remove(VendorNpc);
				NpcIdToVendorSessionId.Remove(CustNpc);
				if (bInApplyCooldown)
				{
					if (FNpcRecord* CustRec = NpcRecords.Find(CustNpc))
					{
						CustRec->VendorCooldownUntilSec = SimTimeSec + static_cast<double>(DefaultVendorCooldownSec);
					}
				}
				VendorSessions.RemoveAtSwap(SessIdx);
				break;
			}
		}
	}
}

const FSpaceCoverRefugeAnchor* FSpaceNpcLivingDirector::FindBestCoverForNpc(
	const FVector& InNpcWorldCm,
	const FVector& InThreatWorldCm) const
{
	const FSpaceCoverRefugeAnchor* BestCover = nullptr;
	float BestScore = 1.0e30f;

	for (const FSpaceCoverRefugeAnchor& Anchor : CoverAnchors)
	{
		const float DistToNpc = static_cast<float>(FVector::Dist(InNpcWorldCm, Anchor.WorldLocationCm));
		if (DistToNpc > 1600.0f)
		{
			continue;
		}
		const FVector ThreatDir = (InThreatWorldCm - Anchor.WorldLocationCm).GetSafeNormal(1e-4f, FVector::ForwardVector);
		const float CoverDot = static_cast<float>(FVector::DotProduct(Anchor.CoverNormalWorld, ThreatDir));
		const float ProtectionBonus = (CoverDot > 0.2f) ? -350.0f : 0.0f;
		const float Score = DistToNpc + ProtectionBonus;
		if (Score < BestScore)
		{
			BestScore = Score;
			BestCover = &Anchor;
		}
	}
	return BestCover;
}

const FSpaceSafeZoneAnchor* FSpaceNpcLivingDirector::FindBestSafeZoneForNpc(
	const FVector& InNpcWorldCm,
	const FVector& InThreatWorldCm) const
{
	const FSpaceSafeZoneAnchor* BestZone = nullptr;
	float BestScore = -1.0e30f;

	for (const FSpaceSafeZoneAnchor& Zone : SafeZones)
	{
		const float DistFromThreat = static_cast<float>(FVector::Dist(Zone.WorldLocationCm, InThreatWorldCm));
		const float DistFromNpc = static_cast<float>(FVector::Dist(Zone.WorldLocationCm, InNpcWorldCm));
		// Favor safe zones far from threat while keeping travel reasonable
		const float Score = DistFromThreat * 1.4f - DistFromNpc * 0.6f;
		if (Score > BestScore)
		{
			BestScore = Score;
			BestZone = &Zone;
		}
	}
	return BestZone;
}

int32 FSpaceNpcLivingDirector::NotifyGunfireEvent(
	const FVector& InThreatWorldCm,
	float InAlertRadiusM,
	float InSeverity01)
{
	const float RadiusCm = FMath::Max(100.0f, InAlertRadiusM * MetersToCm);
	const float ClampedSeverity = FMath::Clamp(InSeverity01, 0.1f, 1.0f);
	int32 AlertedCount = 0;

	// One hiding place, one person. (The places are seats and counters: everybody about ran to the same one, crouched in one another and in whoever sat there.)
	static const bool bPriorShare = FParse::Param(FCommandLine::Get(), TEXT("PriorHideShare"));
	const auto IsFree = [this](const FSpaceCoverRefugeAnchor& Cover, const int32 NpcId)
	{
		for (const TPair<int32, FNpcRecord>& Other : NpcRecords)
		{
			if (Other.Key == NpcId) { continue; }
			const FSpaceCivilianAlertRecord& Alarm = Other.Value.AlertRecord;
			if ((Alarm.State != ESpaceCivilianAlertState::Calm && Alarm.AssignedCoverAnchorId == Cover.AnchorId)
				|| FVector::DistSquared(Other.Value.Pose.WorldLocationCm, Cover.WorldLocationCm) < FMath::Square(95.0)) { return false; }
		}
		return true;
	};

	for (TPair<int32, FNpcRecord>& Entry : NpcRecords)
	{
		FNpcRecord& Rec = Entry.Value;
		const float DistCm = static_cast<float>(FVector::Dist(Rec.Pose.WorldLocationCm, InThreatWorldCm));
		if (DistCm > RadiusCm)
		{
			continue;
		}

		++AlertedCount;
		CancelSocialAndVendorForNpc(Entry.Key, true);

		FSpaceCivilianAlertRecord& Alert = Rec.AlertRecord;
		Alert.NpcId = Entry.Key;
		Alert.LastThreatWorldCm = InThreatWorldCm;
		Alert.TimeSinceLastThreatSec = 0.0f;
		Alert.ThreatSeverity01 = FMath::Max(Alert.ThreatSeverity01, ClampedSeverity);

		const FVector SafeUp = Rec.Pose.PlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
		FVector TowardThreatDir = FVector::ForwardVector;
		Alert.DesiredHeadYawDeg = ComputeTangentFacingYawDeg(
			Rec.Pose.WorldLocationCm,
			InThreatWorldCm,
			SafeUp,
			TowardThreatDir);
		Alert.HeadLookTargetWorldCm = InThreatWorldCm + SafeUp * (SpaceErgonomicStandards::StandingEyeZM * MetersToCm * 0.75f);

		// (With the next shot they keep to the place they were going to.)
		if (!bPriorShare && Alert.State != ESpaceCivilianAlertState::Calm) {}
		else if (const FSpaceCoverRefugeAnchor* Cover = FindBestCoverForNpc(Rec.Pose.WorldLocationCm, InThreatWorldCm); Cover && (bPriorShare || IsFree(*Cover, Entry.Key)))
		{
			Alert.AssignedCoverAnchorId = Cover->AnchorId;
			Alert.AssignedCoverWorldCm = Cover->WorldLocationCm;
		}
		else
		{
			Alert.AssignedCoverAnchorId = INDEX_NONE;
			Alert.AssignedCoverWorldCm = Rec.Pose.WorldLocationCm;
		}

		if (const FSpaceSafeZoneAnchor* SafeZone = FindBestSafeZoneForNpc(Rec.Pose.WorldLocationCm, InThreatWorldCm))
		{
			Alert.AssignedSafeZoneId = SafeZone->SafeZoneId;
			Alert.AssignedSafeZoneWorldCm = SafeZone->WorldLocationCm;
		}
		else
		{
			const FVector AwayDir = (Rec.Pose.WorldLocationCm - InThreatWorldCm).GetSafeNormal(1e-4f, -TowardThreatDir);
			Alert.AssignedSafeZoneId = INDEX_NONE;
			Alert.AssignedSafeZoneWorldCm = Rec.Pose.WorldLocationCm + AwayDir * 2400.0f;
		}

		if (Alert.State == ESpaceCivilianAlertState::Calm)
		{
			Alert.State = ESpaceCivilianAlertState::Startled;
			Alert.StateElapsedSec = 0.0f;
			// (Each in their own time: a street went down and got up again as one.)
			const uint32 Own = (static_cast<uint32>(Entry.Key)*2654435761u) ^ 0x5bd1e995u;
			Alert.StartledDurationSec = .35f+.6f*((Own >> 8) & 255u)/255.f;
			Alert.DuckDurationSec = 2.3f+3.6f*((Own >> 16) & 255u)/255.f;
			Alert.bCrouching = false;
			Alert.AlertOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
			Alert.AlertTargetSpeedCmPerSec = 0.0f;
			Alert.AlertMood = ESpaceConversationMood::Defensive;
			Alert.AlertFacialWeights.BrowFurrow = 0.75f;
			Alert.AlertFacialWeights.Smile = 0.0f;
			Alert.AlertFacialWeights.PostureOpenness = 0.15f;
		}
		else if (Alert.State == ESpaceCivilianAlertState::DuckAndCower
			&& DistCm <= FSpaceCivilianAlertRecord::CloseEscalationDistanceCm)
		{
			Alert.State = ESpaceCivilianAlertState::FleeToSafeZone;
			Alert.StateElapsedSec = 0.0f;
			Alert.bCrouching = false;
			Alert.AlertOverlay = ESpaceLocomotionOverlay::Jog;
			Alert.AlertTargetSpeedCmPerSec = 330.0f;
			Alert.AlertMood = ESpaceConversationMood::Defensive;
		}
	}

	RebuildCachedOutputs();
	return AlertedCount;
}

ESpaceCivilianAlertState FSpaceNpcLivingDirector::GetNpcAlertState(int32 InNpcId) const
{
	if (const FNpcRecord* Rec = NpcRecords.Find(InNpcId))
	{
		return Rec->AlertRecord.State;
	}
	return ESpaceCivilianAlertState::Calm;
}

bool FSpaceNpcLivingDirector::GetNpcAlertRecord(int32 InNpcId, FSpaceCivilianAlertRecord& OutRecord) const
{
	if (const FNpcRecord* Rec = NpcRecords.Find(InNpcId))
	{
		OutRecord = Rec->AlertRecord;
		return true;
	}
	return false;
}

void FSpaceNpcLivingDirector::TickAlertStates(float InDeltaSeconds)
{
	for (TPair<int32, FNpcRecord>& Entry : NpcRecords)
	{
		FSpaceCivilianAlertRecord& Alert = Entry.Value.AlertRecord;
		if (Alert.State == ESpaceCivilianAlertState::Calm)
		{
			continue;
		}

		Alert.StateElapsedSec += InDeltaSeconds;
		Alert.TimeSinceLastThreatSec += InDeltaSeconds;

		switch (Alert.State)
		{
		case ESpaceCivilianAlertState::Startled:
			Alert.bCrouching = false;
			Alert.AlertOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
			Alert.AlertTargetSpeedCmPerSec = 0.0f;
			Alert.AlertMood = ESpaceConversationMood::Defensive;
			Alert.AlertFacialWeights.BrowFurrow = 0.78f;
			Alert.AlertFacialWeights.Smile = 0.0f;
			Alert.AlertFacialWeights.PostureOpenness = 0.15f;
			if (Alert.StateElapsedSec >= Alert.StartledDurationSec)
			{
				Alert.State = ESpaceCivilianAlertState::DuckAndCower;
				Alert.StateElapsedSec = 0.0f;
				Alert.bCrouching = true;
				Alert.AlertOverlay = ESpaceLocomotionOverlay::CombatCoverLow;
				Alert.AlertTargetSpeedCmPerSec = 175.0f;
			}
			break;

		case ESpaceCivilianAlertState::DuckAndCower:
			Alert.bCrouching = true;
			Alert.AlertOverlay = ESpaceLocomotionOverlay::CombatCoverLow;
			Alert.AlertTargetSpeedCmPerSec = 175.0f;
			Alert.AlertMood = ESpaceConversationMood::Defensive;
			Alert.AlertFacialWeights.BrowFurrow = 0.88f;
			Alert.AlertFacialWeights.Smile = 0.0f;
			Alert.AlertFacialWeights.PostureOpenness = 0.08f;
			if (Alert.StateElapsedSec >= Alert.DuckDurationSec)
			{
				Alert.State = ESpaceCivilianAlertState::FleeToSafeZone;
				Alert.StateElapsedSec = 0.0f;
				Alert.bCrouching = false;
				Alert.AlertOverlay = ESpaceLocomotionOverlay::Jog;
				Alert.AlertTargetSpeedCmPerSec = 330.0f;
			}
			break;

		case ESpaceCivilianAlertState::FleeToSafeZone:
			Alert.bCrouching = false;
			Alert.AlertOverlay = ESpaceLocomotionOverlay::Jog;
			Alert.AlertTargetSpeedCmPerSec = 330.0f;
			Alert.AlertMood = ESpaceConversationMood::Defensive;
			Alert.AlertFacialWeights.BrowFurrow = 0.68f;
			Alert.AlertFacialWeights.Smile = 0.0f;
			Alert.AlertFacialWeights.PostureOpenness = 0.20f;
			if (Alert.TimeSinceLastThreatSec >= Alert.CalmDownCooldownSec)
			{
				Alert.State = ESpaceCivilianAlertState::Calm;
				Alert.StateElapsedSec = 0.0f;
				Alert.TimeSinceLastThreatSec = 0.0f;
				Alert.ThreatSeverity01 = 0.0f;
				Alert.bCrouching = false;
				Alert.AlertOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
				Alert.AlertTargetSpeedCmPerSec = 135.0f;
				Alert.AlertMood = ESpaceConversationMood::Neutral;
				Alert.AlertFacialWeights = FSpaceConversationFacialWeights{};
			}
			break;

		case ESpaceCivilianAlertState::Calm:
		default:
			break;
		}
	}
}

void FSpaceNpcLivingDirector::TickSocialPairs(float InDeltaSeconds)
{
	for (int32 PairIdx = SocialPairs.Num() - 1; PairIdx >= 0; --PairIdx)
	{
		FSpaceSocialPairSession& Session = SocialPairs[PairIdx];
		const FNpcRecord* RecA = NpcRecords.Find(Session.NpcAId);
		const FNpcRecord* RecB = NpcRecords.Find(Session.NpcBId);

		if (RecA == nullptr || RecB == nullptr
			|| RecA->AlertRecord.State != ESpaceCivilianAlertState::Calm
			|| RecB->AlertRecord.State != ESpaceCivilianAlertState::Calm)
		{
			EndSocialPair(Session.SessionId);
			continue;
		}

		Session.NpcALocationCm = RecA->Pose.WorldLocationCm;
		Session.NpcBLocationCm = RecB->Pose.WorldLocationCm;
		Session.PlanetUpWorld = RecA->Pose.PlanetUpWorld;
		Session.SessionElapsedSec += InDeltaSeconds;
		Session.TurnElapsedSec += InDeltaSeconds;

		const FVector SafeUp = Session.PlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
		const FVector DeltaCm = Session.NpcBLocationCm - Session.NpcALocationCm;
		const FVector TangentDeltaCm = DeltaCm - SafeUp * FVector::DotProduct(DeltaCm, SafeUp);
		const float DistM = static_cast<float>(TangentDeltaCm.Size()) * CmToMeters;

		if (Session.SessionElapsedSec >= Session.SessionDurationSec
			|| DistM < FSpaceSocialPairSession::MinPairDistanceM * 0.85f
			|| DistM > FSpaceSocialPairSession::MaxPairDistanceM * 1.20f)
		{
			EndSocialPair(Session.SessionId);
			continue;
		}

		while (Session.TurnElapsedSec >= Session.TurnDurationSec)
		{
			Session.TurnElapsedSec -= Session.TurnDurationSec;
			Session.ActiveSpeakerIndex = 1 - Session.ActiveSpeakerIndex;
			++Session.CompletedTurns;
			Session.DeterministicSeed = LivingSplitMix32(Session.DeterministicSeed + 1u);
			Session.TurnDurationSec = FMath::Lerp(
				FSpaceSocialPairSession::MinTurnDurationSec,
				FSpaceSocialPairSession::MaxTurnDurationSec,
				LivingHashUnit01(Session.DeterministicSeed));
		}

		Session.RefreshOutputs();
	}
}

void FSpaceNpcLivingDirector::TickVendorSessions(float InDeltaSeconds)
{
	constexpr float ApproachDurSec = 2.0f;
	constexpr float BrowseDurSec = 4.0f;
	constexpr float TransactDurSec = 3.5f;
	constexpr float FarewellDurSec = 2.0f;

	for (int32 SessIdx = VendorSessions.Num() - 1; SessIdx >= 0; --SessIdx)
	{
		FSpaceVendorCustomerSession& Session = VendorSessions[SessIdx];
		const FNpcRecord* VendorRec = NpcRecords.Find(Session.VendorNpcId);
		const FNpcRecord* CustRec = NpcRecords.Find(Session.CustomerNpcId);

		if (VendorRec == nullptr || CustRec == nullptr
			|| VendorRec->AlertRecord.State != ESpaceCivilianAlertState::Calm
			|| CustRec->AlertRecord.State != ESpaceCivilianAlertState::Calm)
		{
			CancelSocialAndVendorForNpc(Session.VendorNpcId, true);
			continue;
		}

		Session.PhaseElapsedSec += InDeltaSeconds;
		Session.TotalElapsedSec += InDeltaSeconds;

		bool bCompleted = false;
		switch (Session.Phase)
		{
		case ESpaceVendorLoopPhase::Approaching:
			if (Session.PhaseElapsedSec >= ApproachDurSec)
			{
				Session.Phase = ESpaceVendorLoopPhase::BrowsingMenu;
				Session.PhaseElapsedSec = 0.0f;
			}
			break;
		case ESpaceVendorLoopPhase::BrowsingMenu:
			if (Session.PhaseElapsedSec >= BrowseDurSec)
			{
				Session.Phase = ESpaceVendorLoopPhase::Transacting;
				Session.PhaseElapsedSec = 0.0f;
			}
			break;
		case ESpaceVendorLoopPhase::Transacting:
			if (Session.PhaseElapsedSec >= TransactDurSec)
			{
				Session.Phase = ESpaceVendorLoopPhase::Farewell;
				Session.PhaseElapsedSec = 0.0f;
			}
			break;
		case ESpaceVendorLoopPhase::Farewell:
		default:
			if (Session.PhaseElapsedSec >= FarewellDurSec)
			{
				bCompleted = true;
			}
			break;
		}

		if (bCompleted)
		{
			CancelSocialAndVendorForNpc(Session.VendorNpcId, true);
			continue;
		}

		const bool bVendorSpeaking =
			(Session.Phase == ESpaceVendorLoopPhase::Approaching
				|| Session.Phase == ESpaceVendorLoopPhase::Farewell);
		const ESpaceSocialTurnPhase VendorTurnPhase = bVendorSpeaking
			? ESpaceSocialTurnPhase::Talking
			: ESpaceSocialTurnPhase::Nodding;
		const ESpaceSocialTurnPhase CustTurnPhase = bVendorSpeaking
			? ESpaceSocialTurnPhase::Listening
			: ESpaceSocialTurnPhase::Gesturing;

		PopulateSocialCueForParticipant(
			Session.VendorCue,
			Session.VendorNpcId,
			Session.CustomerNpcId,
			VendorRec->Pose.WorldLocationCm,
			CustRec->Pose.WorldLocationCm,
			VendorRec->Pose.PlanetUpWorld,
			Session.CounterSlotKind,
			bVendorSpeaking,
			VendorTurnPhase,
			ESpaceConversationMood::Cheerful,
			Session.PhaseElapsedSec,
			static_cast<uint32>(Session.SessionId * 13));

		PopulateSocialCueForParticipant(
			Session.CustomerCue,
			Session.CustomerNpcId,
			Session.VendorNpcId,
			CustRec->Pose.WorldLocationCm,
			VendorRec->Pose.WorldLocationCm,
			CustRec->Pose.PlanetUpWorld,
			Session.CounterSlotKind,
			!bVendorSpeaking,
			CustTurnPhase,
			ESpaceConversationMood::Neutral,
			Session.PhaseElapsedSec,
			static_cast<uint32>(Session.SessionId * 29));
	}
}

void FSpaceNpcLivingDirector::RebuildCachedOutputs()
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceDailyCues);
	for (TPair<int32, FNpcRecord>& Entry : NpcRecords)
	{
		const int32 NpcId = Entry.Key;
		FNpcRecord& Rec = Entry.Value;
		FSpaceNpcLivingDirectorOutput& Out = Rec.CachedOutput;

		// The schedule owns four arrays of preference names. Keep their
		// storage through the reset of transient expressions and gestures.
		FSpaceNpcScheduleBlockEval Schedule = MoveTemp(Out.Schedule);
		Out = FSpaceNpcLivingDirectorOutput{};
		Out.Schedule = MoveTemp(Schedule);
		Out.NpcId = NpcId;
		Out.Alert = Rec.AlertRecord;

		// Baseline from Time-of-Day Schedule
		Out.ResolvedOverlay = Out.Schedule.SuggestedOverlay;
		Out.ResolvedSpeedCmPerSec = Out.Schedule.TargetSpeedCmPerSec;
		Out.ResolvedMood = Rec.Profile.BaseProfile.Personality.BaselineMood;
		Out.ResolvedGesture = ESpaceConversationGesture::IdleListen;
		Out.ResolvedFacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
			Out.ResolvedMood,
			false,
			Out.ResolvedGesture,
			static_cast<float>(SimTimeSec));
		Out.ResolvedSlotKind = Out.Schedule.PreferredSlotKinds.Num() > 0
			? Out.Schedule.PreferredSlotKinds[0]
			: SpaceNpcSlotIds::SitPlazaBench();
		Out.ResolvedHeldProp = Out.Schedule.SuggestedHeldProp;

		// Ship Crew Roster duty override (when assigned to a registered V7 ship)
		if (Rec.Profile.AssignedShipId != NAME_None)
		{
			if (const FSpaceShipCrewRoster* Roster = ShipRosters.Find(Rec.Profile.AssignedShipId))
			{
				if (const FSpaceShipCrewMember* CrewMember = Roster->FindCrewMember(NpcId))
				{
					Out.bHasShipDuty = true;
					Out.AssignedShipId = Rec.Profile.AssignedShipId;
					Out.ShipDuty = CrewMember->ActiveDuty;
					Out.ShipStationName = CrewMember->AssignedStationName;
					Out.ShipTargetWorldCm = CrewMember->bIsSeated
						? CrewMember->TargetSeatWorldCm
						: CrewMember->TargetStandWorldCm;
					Out.ResolvedSlotKind = CrewMember->ActiveSlotKind;
					if (CrewMember->ActiveDuty == ESpaceShipCrewDuty::Pilot
						|| CrewMember->ActiveDuty == ESpaceShipCrewDuty::CopilotWeapons)
					{
						Out.ResolvedOverlay = ESpaceLocomotionOverlay::SeatedPilotPrimary;
					}
					else if (CrewMember->ActiveDuty == ESpaceShipCrewDuty::FlightEngineer)
					{
						Out.ResolvedOverlay = ESpaceLocomotionOverlay::SeatedEngineeringSecondary;
					}
					else if (CrewMember->ActiveDuty == ESpaceShipCrewDuty::CargoDeckLoader)
					{
						Out.ResolvedOverlay = ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
					}
					else if (CrewMember->ActiveDuty == ESpaceShipCrewDuty::PreflightDeckCheck)
					{
						Out.ResolvedOverlay = ESpaceLocomotionOverlay::OperateWallPanel;
					}
				}
			}
		}

		// Synchronized 2-NPC Social Pair overlay (when Calm)
		if (const FSpaceSocialPairSession* SocialSession = FindSocialPairForNpc(NpcId))
		{
			const FSpaceSocialCueOutput& MyCue =
				(SocialSession->NpcAId == NpcId) ? SocialSession->CueA : SocialSession->CueB;
			Out.SocialCue = MyCue;
			Out.ResolvedMood = MyCue.Mood;
			Out.ResolvedGesture = MyCue.Gesture;
			Out.ResolvedFacialWeights = MyCue.FacialWeights;
			Out.ResolvedLookAtWorldCm = MyCue.LookAtEyeWorldCm;
			Out.bHasLookAtTarget = MyCue.bHasLookAtTarget;
			Out.bIsSpeaking = MyCue.bIsSpeaking;
			Out.DesiredFacingYawDeg = MyCue.DesiredFacingYawDeg;
		}

		// Vendor-Customer counter loop overlay (when Calm)
		if (const int32* VendorSessIdPtr = NpcIdToVendorSessionId.Find(NpcId))
		{
			for (const FSpaceVendorCustomerSession& VSess : VendorSessions)
			{
				if (VSess.SessionId == *VendorSessIdPtr)
				{
					const FSpaceSocialCueOutput& VCue =
						(VSess.VendorNpcId == NpcId) ? VSess.VendorCue : VSess.CustomerCue;
					Out.bHasVendorSession = true;
					Out.VendorPhase = VSess.Phase;
					Out.SocialCue = VCue;
					Out.ResolvedMood = VCue.Mood;
					Out.ResolvedGesture = VCue.Gesture;
					Out.ResolvedFacialWeights = VCue.FacialWeights;
					Out.ResolvedLookAtWorldCm = VCue.LookAtEyeWorldCm;
					Out.bHasLookAtTarget = VCue.bHasLookAtTarget;
					Out.bIsSpeaking = VCue.bIsSpeaking;
					Out.DesiredFacingYawDeg = VCue.DesiredFacingYawDeg;
					Out.ResolvedSlotKind = VSess.CounterSlotKind;
					break;
				}
			}
		}

		// Highest priority: Dynamic Gunfire / Threat Alert override!
		if (Rec.AlertRecord.State != ESpaceCivilianAlertState::Calm)
		{
			Out.ResolvedOverlay = Rec.AlertRecord.AlertOverlay;
			Out.ResolvedSpeedCmPerSec = Rec.AlertRecord.AlertTargetSpeedCmPerSec;
			Out.ResolvedMood = Rec.AlertRecord.AlertMood;
			Out.ResolvedFacialWeights = Rec.AlertRecord.AlertFacialWeights;
			Out.bIsCrouching = Rec.AlertRecord.bCrouching;
			Out.bIsSpeaking = false;
			Out.ResolvedGesture = ESpaceConversationGesture::CrossArmsDefensive;
			Out.ResolvedLookAtWorldCm = Rec.AlertRecord.HeadLookTargetWorldCm;
			Out.bHasLookAtTarget = (Rec.AlertRecord.State == ESpaceCivilianAlertState::Startled
				|| Rec.AlertRecord.State == ESpaceCivilianAlertState::DuckAndCower);
			Out.DesiredFacingYawDeg = Rec.AlertRecord.DesiredHeadYawDeg;
		}
	}
}

void FSpaceNpcLivingDirector::Tick(float InDeltaSeconds, double InLocalPlanetSolarHour)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceDailyLife);
	const float ClampedDt = FMath::Clamp(InDeltaSeconds, 0.0f, 1.0f);
	SimTimeSec += static_cast<double>(ClampedDt);
	LastLocalSolarHour = FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(InLocalPlanetSolarHour);

	// Regenerate slot preferences at 4–7 Hz during a settled shift.
	// The blend around a change of shift, time jumps, speech, gestures
	// and responsiveness to nearby activity still update every tick.
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(SpaceShiftPreferences);
		for (TPair<int32, FNpcRecord>& Entry : NpcRecords)
		{
			FNpcRecord& Rec = Entry.Value;
			const auto& Current = Rec.CachedOutput.Schedule;
			const double HourDelta = FMath::Abs(LastLocalSolarHour - Current.RawSolarHour);
			if (HourDelta > 0. && (SimTimeSec >= Rec.ScheduleDueSec || HourDelta > .015 ||
				Current.PhaseBlendAlpha < 1.f))
			{
				Rec.CachedOutput.Schedule = EvaluateScheduleBlock(Rec.Profile, LastLocalSolarHour);
				Rec.ScheduleDueSec = SimTimeSec + .144 + .088 * LivingHashUnit01(static_cast<uint32>(Entry.Key));
			}
		}
	}

	// 2. Advance dynamic gunfire/threat civilian reaction state machines
	TickAlertStates(ClampedDt);

	// 3. Advance active 2-NPC social conversations & vendor-customer loops
	TickSocialPairs(ClampedDt);
	TickVendorSessions(ClampedDt);

	// 4. Refresh V7 ship crew deck rosters for current solar watch hour
	for (TPair<FName, FSpaceShipCrewRoster>& ShipEntry : ShipRosters)
	{
		ShipEntry.Value.AssignCrew(LastLocalSolarHour);
	}

	// 5. Synthesize unified per-NPC outputs for SpaceAnimInstance & SpaceMetaHuman
	RebuildCachedOutputs();
}

bool FSpaceNpcLivingDirector::GetNpcOutput(int32 InNpcId, FSpaceNpcLivingDirectorOutput& OutOutput) const
{
	if (const FNpcRecord* Rec = NpcRecords.Find(InNpcId))
	{
		OutOutput = Rec->CachedOutput;
		return true;
	}
	return false;
}

bool FSpaceNpcLivingDirector::ApplyToAnimBridge(int32 InNpcId, FSpaceNpcAnimBridgeState& InOutBridge) const
{
	const FNpcRecord* Rec = NpcRecords.Find(InNpcId);
	if (Rec == nullptr)
	{
		return false;
	}

	const FSpaceNpcLivingDirectorOutput& Out = Rec->CachedOutput;
	InOutBridge.PlanetUpWorld = Rec->Pose.PlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
	InOutBridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(Out.ResolvedOverlay);
	InOutBridge.LayerSpec.MaxSpeedCmPerSec = Out.ResolvedSpeedCmPerSec;
	InOutBridge.Mood = Out.ResolvedMood;
	InOutBridge.Gesture = Out.ResolvedGesture;
	InOutBridge.FacialWeights = Out.ResolvedFacialWeights;
	InOutBridge.bIsSpeaking = Out.bIsSpeaking;
	InOutBridge.bHasLookAtTarget = Out.bHasLookAtTarget;
	InOutBridge.LookAtWorldCm = Out.ResolvedLookAtWorldCm;
	InOutBridge.ActiveSlotKind = Out.ResolvedSlotKind;
	InOutBridge.HeldPropId = Out.ResolvedHeldProp;
	return true;
}

float FSpaceNpcLivingDirector::ComputeTangentFacingYawDeg(
	const FVector& InFromWorldCm,
	const FVector& InToWorldCm,
	const FVector& InPlanetUpWorld,
	FVector& OutFacingDirWorld)
{
	const FVector SafeUp = InPlanetUpWorld.GetSafeNormal(1e-4f, FVector::UpVector);
	const FVector RawDelta = InToWorldCm - InFromWorldCm;
	const FVector TangentDelta = RawDelta - SafeUp * FVector::DotProduct(RawDelta, SafeUp);
	if (TangentDelta.SizeSquared() < 1e-6)
	{
		OutFacingDirWorld = FVector::ForwardVector;
		return 0.0f;
	}

	OutFacingDirWorld = TangentDelta.GetSafeNormal();

	// Construct stable orthonormal tangent frame (East/North) around PlanetUpWorld
	const FVector RefAxis = (FMath::Abs(FVector::DotProduct(SafeUp, FVector::ForwardVector)) < 0.95)
		? FVector::ForwardVector
		: FVector::RightVector;
	const FVector TangentX = (RefAxis - SafeUp * FVector::DotProduct(RefAxis, SafeUp)).GetSafeNormal();
	const FVector TangentY = FVector::CrossProduct(SafeUp, TangentX).GetSafeNormal();

	const double LocalX = FVector::DotProduct(OutFacingDirWorld, TangentX);
	const double LocalY = FVector::DotProduct(OutFacingDirWorld, TangentY);
	return static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(LocalY, LocalX)));
}

FName FSpaceNpcLivingDirector::SchedulePhaseToName(ESpaceDailySchedulePhase InPhase)
{
	switch (InPhase)
	{
	case ESpaceDailySchedulePhase::MorningCommuteCafe:
		return FName(TEXT("MorningCommuteCafe"));
	case ESpaceDailySchedulePhase::MiddayWorkShift:
		return FName(TEXT("MiddayWorkShift"));
	case ESpaceDailySchedulePhase::EveningSocialDiner:
		return FName(TEXT("EveningSocialDiner"));
	case ESpaceDailySchedulePhase::NightRestBunk:
	default:
		return FName(TEXT("NightRestBunk"));
	}
}

FName FSpaceNpcLivingDirector::TurnPhaseToName(ESpaceSocialTurnPhase InPhase)
{
	switch (InPhase)
	{
	case ESpaceSocialTurnPhase::Talking:
		return FName(TEXT("Talking"));
	case ESpaceSocialTurnPhase::Listening:
		return FName(TEXT("Listening"));
	case ESpaceSocialTurnPhase::Nodding:
		return FName(TEXT("Nodding"));
	case ESpaceSocialTurnPhase::Gesturing:
	default:
		return FName(TEXT("Gesturing"));
	}
}

FName FSpaceNpcLivingDirector::AlertStateToName(ESpaceCivilianAlertState InState)
{
	switch (InState)
	{
	case ESpaceCivilianAlertState::Calm:
		return FName(TEXT("Calm"));
	case ESpaceCivilianAlertState::Startled:
		return FName(TEXT("Startled"));
	case ESpaceCivilianAlertState::DuckAndCower:
		return FName(TEXT("DuckAndCower"));
	case ESpaceCivilianAlertState::FleeToSafeZone:
	default:
		return FName(TEXT("FleeToSafeZone"));
	}
}

FName FSpaceNpcLivingDirector::ShipCrewDutyToName(ESpaceShipCrewDuty InDuty)
{
	switch (InDuty)
	{
	case ESpaceShipCrewDuty::Pilot:
		return FName(TEXT("Pilot"));
	case ESpaceShipCrewDuty::CopilotWeapons:
		return FName(TEXT("CopilotWeapons"));
	case ESpaceShipCrewDuty::FlightEngineer:
		return FName(TEXT("FlightEngineer"));
	case ESpaceShipCrewDuty::CargoDeckLoader:
		return FName(TEXT("CargoDeckLoader"));
	case ESpaceShipCrewDuty::OffDutyBunkRest:
		return FName(TEXT("OffDutyBunkRest"));
	case ESpaceShipCrewDuty::PreflightDeckCheck:
	default:
		return FName(TEXT("PreflightDeckCheck"));
	}
}
