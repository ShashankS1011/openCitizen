#include "SpaceSmartObjectRegistry.h"
#include "SpacePieceFronts.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	bool ReadFiniteJsonNumber(const TSharedPtr<FJsonValue>& InVal, double& OutNum)
	{
		if (!InVal.IsValid() || InVal->Type != EJson::Number)
		{
			return false;
		}
		const double Parsed = InVal->AsNumber();
		if (!FMath::IsFinite(Parsed))
		{
			return false;
		}
		OutNum = Parsed;
		return true;
	}

	bool ParseVec3ArrayField(const TSharedPtr<FJsonObject>& InObj, const TCHAR* FieldName, FVector& OutVec)
	{
		if (!InObj.IsValid())
		{
			return false;
		}
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (!InObj->TryGetArrayField(FieldName, ArrPtr) || ArrPtr == nullptr || ArrPtr->Num() < 3)
		{
			return false;
		}
		double X = 0.0;
		double Y = 0.0;
		double Z = 0.0;
		if (!ReadFiniteJsonNumber((*ArrPtr)[0], X)
			|| !ReadFiniteJsonNumber((*ArrPtr)[1], Y)
			|| !ReadFiniteJsonNumber((*ArrPtr)[2], Z))
		{
			return false;
		}
		OutVec = FVector(X, Y, Z);
		return true;
	}

	void ParseStringArrayField(const TSharedPtr<FJsonObject>& InObj, const TCHAR* FieldName, TArray<FString>& OutStrings)
	{
		OutStrings.Reset();
		if (!InObj.IsValid())
		{
			return;
		}
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (!InObj->TryGetArrayField(FieldName, ArrPtr) || ArrPtr == nullptr)
		{
			return;
		}
		OutStrings.Reserve(ArrPtr->Num());
		for (const TSharedPtr<FJsonValue>& EntryVal : *ArrPtr)
		{
			if (EntryVal.IsValid() && EntryVal->Type == EJson::String)
			{
				const FString EntryStr = EntryVal->AsString();
				if (!EntryStr.IsEmpty())
				{
					OutStrings.Add(EntryStr);
				}
			}
		}
	}

	FString ExtractShortPartKeyLower(const FString& InRaw)
	{
		FString Trimmed = InRaw.TrimStartAndEnd();
		if (Trimmed.IsEmpty())
		{
			return FString();
		}

		// Strip "/Game/Art/.../" directory prefix if present.
		int32 LastSlashIdx = INDEX_NONE;
		if (Trimmed.FindLastChar(TEXT('/'), LastSlashIdx))
		{
			Trimmed = Trimmed.Mid(LastSlashIdx + 1);
		}
		int32 LastBackslashIdx = INDEX_NONE;
		if (Trimmed.FindLastChar(TEXT('\\'), LastBackslashIdx))
		{
			Trimmed = Trimmed.Mid(LastBackslashIdx + 1);
		}

		// Strip ".SM_foo" UE object suffix or ".glb" / ".uasset" extension.
		int32 DotIdx = INDEX_NONE;
		if (Trimmed.FindChar(TEXT('.'), DotIdx))
		{
			Trimmed = Trimmed.Left(DotIdx);
		}

		FString LowerKey = Trimmed.ToLower();
		if (LowerKey.StartsWith(TEXT("sm_")))
		{
			LowerKey.RightChopInline(3);
		}
		return LowerKey;
	}

	FVector LocalMetersToUECm(const FVector& LocalM, const bool bModularYMirror)
	{
		return FVector(
			LocalM.X * 100.0,
			(bModularYMirror ? -LocalM.Y : LocalM.Y) * 100.0,
			LocalM.Z * 100.0);
	}

	FVector LocalFacingToUE(const FVector& FacingM, const bool bModularYMirror)
	{
		const FVector Mirrored(FacingM.X, bModularYMirror ? -FacingM.Y : FacingM.Y, FacingM.Z);
		const FVector Norm = Mirrored.GetSafeNormal();
		return Norm.IsNearlyZero() ? FVector::ForwardVector : Norm;
	}

	uint32 ParseCoverOverlayMask(
		const FString& InOverlayStr,
		FString& OutSlotKindName,
		FString& OutContextualAnimPath)
	{
		const FString Lower = InOverlayStr.TrimStartAndEnd().ToLower();
		if (Lower == TEXT("combatcoverlow") || Lower == TEXT("combat_cover_low"))
		{
			OutSlotKindName = TEXT("combat_cover_low");
			OutContextualAnimPath = TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverLow");
			return ESpaceSmartSlotKind::CombatCoverLow;
		}
		if (Lower == TEXT("combatcoverhigh") || Lower == TEXT("combat_cover_high"))
		{
			OutSlotKindName = TEXT("combat_cover_high");
			OutContextualAnimPath = TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverHigh");
			return ESpaceSmartSlotKind::CombatCoverHigh;
		}
		OutSlotKindName.Reset();
		OutContextualAnimPath.Reset();
		return ESpaceSmartSlotKind::None;
	}
}

FString FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath()
{
	return FPaths::Combine(
		FPaths::ProjectContentDir(),
		TEXT("Animation"),
		TEXT("SmartObjects"),
		TEXT("prop_interaction_registry.json"));
}

FString FSpaceSmartObjectRegistry::ResolveDefaultCoverPropsPath()
{
	return FPaths::Combine(
		FPaths::ProjectContentDir(),
		TEXT("Animation"),
		TEXT("SmartObjects"),
		TEXT("combat_cover_and_weapon_stances.json"));
}

uint32 FSpaceSmartObjectRegistry::SlotKindFromString(const FString& InKindStr)
{
	const FString KindLower = InKindStr.TrimStartAndEnd().ToLower();
	if (KindLower == TEXT("sit_office_chair"))        return ESpaceSmartSlotKind::SitOfficeChair;
	if (KindLower == TEXT("sit_diner_booth"))         return ESpaceSmartSlotKind::SitDinerBooth;
	if (KindLower == TEXT("sit_bar_stool_high"))      return ESpaceSmartSlotKind::SitBarStoolHigh;
	if (KindLower == TEXT("sit_plaza_bench"))         return ESpaceSmartSlotKind::SitPlazaBench;
	if (KindLower == TEXT("sit_transit_bench"))       return ESpaceSmartSlotKind::SitTransitBench;
	if (KindLower == TEXT("sit_lounge_low"))          return ESpaceSmartSlotKind::SitLoungeLow;
	if (KindLower == TEXT("sit_floor_cushion"))       return ESpaceSmartSlotKind::SitFloorCushion;
	if (KindLower == TEXT("lie_bunk_sleep"))          return ESpaceSmartSlotKind::LieBunkSleep;
	if (KindLower == TEXT("stand_vendor_counter"))    return ESpaceSmartSlotKind::StandVendorCounter;
	if (KindLower == TEXT("stand_kiosk_browse"))      return ESpaceSmartSlotKind::StandKioskBrowse;
	if (KindLower == TEXT("stand_console_operate"))   return ESpaceSmartSlotKind::StandConsoleOperate;
	if (KindLower == TEXT("stand_workbench_repair"))  return ESpaceSmartSlotKind::StandWorkbenchRepair;
	if (KindLower == TEXT("stand_button_press"))      return ESpaceSmartSlotKind::StandButtonPress;
	if (KindLower == TEXT("stand_crate_pickup_drop")) return ESpaceSmartSlotKind::StandCratePickupDrop;
	if (KindLower == TEXT("stand_elevator_ride"))     return ESpaceSmartSlotKind::StandElevatorRide;
	if (KindLower == TEXT("sit_pilot_helm"))          return ESpaceSmartSlotKind::SitPilotHelm;
	if (KindLower == TEXT("sit_engineering_chair"))   return ESpaceSmartSlotKind::SitEngineeringChair;
	if (KindLower == TEXT("combat_cover_low"))        return ESpaceSmartSlotKind::CombatCoverLow;
	if (KindLower == TEXT("combat_cover_high"))       return ESpaceSmartSlotKind::CombatCoverHigh;
	if (KindLower == TEXT("sit_turret_gunner"))       return ESpaceSmartSlotKind::SitTurretGunner;
	return ESpaceSmartSlotKind::None;
}

bool FSpaceSmartObjectRegistry::MoodFromString(const FString& InMoodStr, ESpaceNpcMood& OutMood)
{
	const FString MoodLower = InMoodStr.TrimStartAndEnd().ToLower();
	if (MoodLower == TEXT("neutral"))
	{
		OutMood = ESpaceNpcMood::Neutral;
		return true;
	}
	if (MoodLower == TEXT("cheerful"))
	{
		OutMood = ESpaceNpcMood::Cheerful;
		return true;
	}
	if (MoodLower == TEXT("defensive"))
	{
		OutMood = ESpaceNpcMood::Defensive;
		return true;
	}
	if (MoodLower == TEXT("angry"))
	{
		OutMood = ESpaceNpcMood::Angry;
		return true;
	}
	return false;
}

FSpaceNpcMoodCurves FSpaceSmartObjectRegistry::GetMoodCurves(const ESpaceNpcMood Mood)
{
	FSpaceNpcMoodCurves Curves;
	Curves.Mood = Mood;
	switch (Mood)
	{
	case ESpaceNpcMood::Cheerful:
		Curves.MouthSmile = 0.72f;
		Curves.MouthFrown = 0.0f;
		Curves.BrowRaise = 0.34f;
		Curves.BrowFurrow = 0.0f;
		Curves.EyeSquint = 0.42f;
		Curves.JawClench = 0.05f;
		Curves.HeadTiltDeg = 5.5f;
		Curves.SpineLeanDeg = 4.5f;
		Curves.ArmCrossWeight = 0.0f;
		Curves.GestureEnergy = 0.82f;
		Curves.BlinkRateScale = 1.05f;
		break;

	case ESpaceNpcMood::Defensive:
		Curves.MouthSmile = 0.0f;
		Curves.MouthFrown = 0.32f;
		Curves.BrowRaise = 0.14f;
		Curves.BrowFurrow = 0.48f;
		Curves.EyeSquint = 0.24f;
		Curves.JawClench = 0.44f;
		Curves.HeadTiltDeg = -4.0f;
		Curves.SpineLeanDeg = -6.0f;
		Curves.ArmCrossWeight = 0.85f;
		Curves.GestureEnergy = 0.22f;
		Curves.BlinkRateScale = 1.35f;
		break;

	case ESpaceNpcMood::Angry:
		Curves.MouthSmile = 0.0f;
		Curves.MouthFrown = 0.68f;
		Curves.BrowRaise = 0.0f;
		Curves.BrowFurrow = 0.88f;
		Curves.EyeSquint = 0.56f;
		Curves.JawClench = 0.84f;
		Curves.HeadTiltDeg = -2.5f;
		Curves.SpineLeanDeg = 7.5f;
		Curves.ArmCrossWeight = 0.15f;
		Curves.GestureEnergy = 0.92f;
		Curves.BlinkRateScale = 0.72f;
		break;

	case ESpaceNpcMood::Neutral:
	default:
		Curves.MouthSmile = 0.10f;
		Curves.MouthFrown = 0.0f;
		Curves.BrowRaise = 0.05f;
		Curves.BrowFurrow = 0.04f;
		Curves.EyeSquint = 0.06f;
		Curves.JawClench = 0.08f;
		Curves.HeadTiltDeg = 0.0f;
		Curves.SpineLeanDeg = 1.0f;
		Curves.ArmCrossWeight = 0.0f;
		Curves.GestureEnergy = 0.45f;
		Curves.BlinkRateScale = 1.0f;
		break;
	}
	return Curves;
}

void FSpaceSmartObjectRegistry::Reset()
{
	ClearLiveInstances();
	PropDefs.Reset();
	DistinctFamilies.Reset();
	PartIdLowerToDefIndex.Reset();
	MeshPathLowerToDefIndex.Reset();
	FamilyLowerToDefIndex.Reset();
	ClearCoverDefinitions();
	ShipStationTemplates.Reset();
	ShipStationSummaries.Reset();
}

void FSpaceSmartObjectRegistry::ClearCoverDefinitions()
{
	CoverPropDefs.Reset();
	CoverDistinctFamilies.Reset();
	CoverPartIdLowerToDefIndex.Reset();
	CoverMeshPathLowerToDefIndex.Reset();
	CoverFamilyLowerToDefIndex.Reset();
	CoverLowPropCounter = 0;
	CoverHighPropCounter = 0;
}

void FSpaceSmartObjectRegistry::ClearLiveInstances()
{
	LiveSlots.Reset();
	FreeSlotIndices.Reset();
	SpatialGrid.Reset();
	BuildingToSlots.Reset();
	SiteToBuildings.Reset();
	ClaimHandleToSlotIndex.Reset();
	LiveSlotCounter = 0;
	ActiveClaimCounter = 0;
	NextClaimHandle = 1;
}

bool FSpaceSmartObjectRegistry::LoadFromFile(const FString& InFilePath, FString* OutError)
{
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *InFilePath))
	{
		if (OutError != nullptr)
		{
			*OutError = FString::Printf(TEXT("Failed to read SmartObject registry file: %s"), *InFilePath);
		}
		return false;
	}

	TSharedPtr<FJsonObject> ParsedRoot;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, ParsedRoot) || !ParsedRoot.IsValid())
	{
		if (OutError != nullptr)
		{
			*OutError = FString::Printf(TEXT("Failed to parse JSON in SmartObject registry file: %s"), *InFilePath);
		}
		return false;
	}

	return LoadFromJsonObject(ParsedRoot, OutError);
}

bool FSpaceSmartObjectRegistry::LoadFromJsonObject(const TSharedPtr<FJsonObject>& InRoot, FString* OutError)
{
	if (!InRoot.IsValid())
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("Null JSON root object passed to FSpaceSmartObjectRegistry::LoadFromJsonObject");
		}
		return false;
	}

	const TArray<TSharedPtr<FJsonValue>>* PropsArrPtr = nullptr;
	if (!InRoot->TryGetArrayField(TEXT("props"), PropsArrPtr) || PropsArrPtr == nullptr)
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("SmartObject registry JSON missing required 'props' array");
		}
		return false;
	}

	Reset();
	PropDefs.Reserve(PropsArrPtr->Num());

	for (const TSharedPtr<FJsonValue>& PropVal : *PropsArrPtr)
	{
		if (!PropVal.IsValid() || PropVal->Type != EJson::Object)
		{
			continue;
		}
		const TSharedPtr<FJsonObject> PropObj = PropVal->AsObject();
		if (!PropObj.IsValid())
		{
			continue;
		}

		FSpacePropInteractionDef Def;
		if (!PropObj->TryGetStringField(TEXT("part_id"), Def.PartId) || Def.PartId.IsEmpty())
		{
			continue;
		}
		PropObj->TryGetStringField(TEXT("family"), Def.Family);
		double PropTierDbl = 1.0;
		if (PropObj->TryGetNumberField(TEXT("vertical_slice_tier"), PropTierDbl))
		{
			Def.VerticalSliceTier = static_cast<int32>(FMath::RoundToInt(PropTierDbl));
		}
		PropObj->TryGetStringField(TEXT("ue_static_mesh"), Def.UEStaticMeshPath);
		PropObj->TryGetStringField(TEXT("source_glb"), Def.SourceGlb);
		PropObj->TryGetStringField(TEXT("bounds_source"), Def.BoundsSource);

		const TSharedPtr<FJsonObject>* BoundsObjPtr = nullptr;
		if (PropObj->TryGetObjectField(TEXT("mesh_bounds_local_m"), BoundsObjPtr) && BoundsObjPtr != nullptr && BoundsObjPtr->IsValid())
		{
			ParseVec3ArrayField(*BoundsObjPtr, TEXT("min"), Def.BoundsMinM);
			ParseVec3ArrayField(*BoundsObjPtr, TEXT("max"), Def.BoundsMaxM);
			ParseVec3ArrayField(*BoundsObjPtr, TEXT("size"), Def.BoundsSizeM);
		}

		const TArray<TSharedPtr<FJsonValue>>* SlotsArrPtr = nullptr;
		if (PropObj->TryGetArrayField(TEXT("slots"), SlotsArrPtr) && SlotsArrPtr != nullptr)
		{
			Def.Slots.Reserve(SlotsArrPtr->Num());
			for (const TSharedPtr<FJsonValue>& SlotVal : *SlotsArrPtr)
			{
				if (!SlotVal.IsValid() || SlotVal->Type != EJson::Object)
				{
					continue;
				}
				const TSharedPtr<FJsonObject> SlotObj = SlotVal->AsObject();
				if (!SlotObj.IsValid())
				{
					continue;
				}

				FSpaceSmartObjectSlotDef SlotDef;
				if (!SlotObj->TryGetStringField(TEXT("slot_name"), SlotDef.SlotName) || SlotDef.SlotName.IsEmpty())
				{
					continue;
				}
				SlotObj->TryGetStringField(TEXT("slot_kind"), SlotDef.SlotKindName);
				SlotDef.SlotKindMask = SlotKindFromString(SlotDef.SlotKindName);
				SlotObj->TryGetStringField(TEXT("contextual_anim"), SlotDef.ContextualAnimPath);
				ParseStringArrayField(SlotObj, TEXT("activity_tags"), SlotDef.ActivityTags);
				ParseVec3ArrayField(SlotObj, TEXT("entry_stand_local_m"), SlotDef.EntryStandLocalM);
				SlotDef.bHasSeatHip = ParseVec3ArrayField(SlotObj, TEXT("seat_hip_local_m"), SlotDef.SeatHipLocalM);

				FVector ParsedFacing = FVector::ForwardVector;
				if (ParseVec3ArrayField(SlotObj, TEXT("facing_local"), ParsedFacing))
				{
					const FVector NormFacing = ParsedFacing.GetSafeNormal();
					SlotDef.FacingLocal = NormFacing.IsNearlyZero() ? FVector::ForwardVector : NormFacing;
				}
				SlotDef.bHasHandIK = ParseVec3ArrayField(SlotObj, TEXT("hand_ik_target_local_m"), SlotDef.HandIKTargetLocalM);
				ParseStringArrayField(SlotObj, TEXT("partner_slots"), SlotDef.PartnerSlotNames);
				ParseStringArrayField(SlotObj, TEXT("held_prop_pool"), SlotDef.HeldPropPool);

				TArray<FString> RawMoodStrings;
				ParseStringArrayField(SlotObj, TEXT("supported_moods"), RawMoodStrings);
				for (const FString& RawMood : RawMoodStrings)
				{
					ESpaceNpcMood ParsedMood = ESpaceNpcMood::Neutral;
					if (MoodFromString(RawMood, ParsedMood))
					{
						SlotDef.SupportedMoods.AddUnique(ParsedMood);
					}
				}
				if (SlotDef.SupportedMoods.IsEmpty())
				{
					SlotDef.SupportedMoods.Add(ESpaceNpcMood::Neutral);
				}

				bool bAllowPl = true;
				if (SlotObj->TryGetBoolField(TEXT("allow_player"), bAllowPl))
				{
					SlotDef.bAllowPlayer = bAllowPl;
				}
				bool bAllowAi = true;
				if (SlotObj->TryGetBoolField(TEXT("allow_npc"), bAllowAi))
				{
					SlotDef.bAllowNpc = bAllowAi;
				}
				double SlotTierDbl = static_cast<double>(Def.VerticalSliceTier);
				if (SlotObj->TryGetNumberField(TEXT("vertical_slice_tier"), SlotTierDbl))
				{
					SlotDef.VerticalSliceTier = static_cast<int32>(FMath::RoundToInt(SlotTierDbl));
				}

				Def.Slots.Add(MoveTemp(SlotDef));
			}
		}

		SpacePieceFronts::Settle(Def);
		const int32 DefIdx = PropDefs.Add(MoveTemp(Def));
		const FSpacePropInteractionDef& StoredDef = PropDefs[DefIdx];

		PartIdLowerToDefIndex.Add(StoredDef.PartId.ToLower(), DefIdx);
		if (!StoredDef.UEStaticMeshPath.IsEmpty())
		{
			MeshPathLowerToDefIndex.Add(StoredDef.UEStaticMeshPath.ToLower(), DefIdx);
			const FString ShortMeshKey = ExtractShortPartKeyLower(StoredDef.UEStaticMeshPath);
			if (!ShortMeshKey.IsEmpty() && !PartIdLowerToDefIndex.Contains(ShortMeshKey))
			{
				PartIdLowerToDefIndex.Add(ShortMeshKey, DefIdx);
			}
		}
		if (!StoredDef.Family.IsEmpty())
		{
			const FString FamLower = StoredDef.Family.ToLower();
			DistinctFamilies.Add(FamLower);
			if (!FamilyLowerToDefIndex.Contains(FamLower))
			{
				FamilyLowerToDefIndex.Add(FamLower, DefIdx);
			}
		}
	}

	// Optional ship_station_bindings section (V7 ship seats, bunks, doors, elevator panels).
	const TSharedPtr<FJsonObject>* ShipBindingsObjPtr = nullptr;
	if (InRoot->TryGetObjectField(TEXT("ship_station_bindings"), ShipBindingsObjPtr)
		&& ShipBindingsObjPtr != nullptr
		&& ShipBindingsObjPtr->IsValid())
	{
		const TSharedPtr<FJsonObject>* TemplatesObjPtr = nullptr;
		if ((*ShipBindingsObjPtr)->TryGetObjectField(TEXT("slot_templates"), TemplatesObjPtr)
			&& TemplatesObjPtr != nullptr
			&& TemplatesObjPtr->IsValid())
		{
			for (const auto& TplPair : (*TemplatesObjPtr)->Values)
			{
				if (!TplPair.Value.IsValid() || TplPair.Value->Type != EJson::Object)
				{
					continue;
				}
				const TSharedPtr<FJsonObject> TplObj = TplPair.Value->AsObject();
				if (!TplObj.IsValid())
				{
					continue;
				}
				FSpaceShipStationTemplate Tpl;
				Tpl.StationRole = FString(TplPair.Key);
				TplObj->TryGetStringField(TEXT("slot_kind"), Tpl.SlotKindName);
				Tpl.SlotKindMask = SlotKindFromString(Tpl.SlotKindName);
				TplObj->TryGetStringField(TEXT("contextual_anim"), Tpl.ContextualAnimPath);
				ParseStringArrayField(TplObj, TEXT("activity_tags"), Tpl.ActivityTags);
				double TplTierDbl = 1.0;
				if (TplObj->TryGetNumberField(TEXT("vertical_slice_tier"), TplTierDbl))
				{
					Tpl.VerticalSliceTier = static_cast<int32>(FMath::RoundToInt(TplTierDbl));
				}
				ShipStationTemplates.Add(MoveTemp(Tpl));
			}
		}

		const TSharedPtr<FJsonObject>* ShipsObjPtr = nullptr;
		if ((*ShipBindingsObjPtr)->TryGetObjectField(TEXT("ships"), ShipsObjPtr)
			&& ShipsObjPtr != nullptr
			&& ShipsObjPtr->IsValid())
		{
			for (const auto& ShipPair : (*ShipsObjPtr)->Values)
			{
				if (!ShipPair.Value.IsValid() || ShipPair.Value->Type != EJson::Object)
				{
					continue;
				}
				const TSharedPtr<FJsonObject> ShipObj = ShipPair.Value->AsObject();
				if (!ShipObj.IsValid())
				{
					continue;
				}
				FSpaceShipStationSummary Summary;
				Summary.ShipId = FString(ShipPair.Key);
				double ValDbl = 0.0;
				if (ShipObj->TryGetNumberField(TEXT("stations"), ValDbl))   Summary.Stations = static_cast<int32>(FMath::RoundToInt(ValDbl));
				if (ShipObj->TryGetNumberField(TEXT("bunks"), ValDbl))      Summary.Bunks = static_cast<int32>(FMath::RoundToInt(ValDbl));
				if (ShipObj->TryGetNumberField(TEXT("doors"), ValDbl))      Summary.Doors = static_cast<int32>(FMath::RoundToInt(ValDbl));
				if (ShipObj->TryGetNumberField(TEXT("elevators"), ValDbl))  Summary.Elevators = static_cast<int32>(FMath::RoundToInt(ValDbl));
				if (ShipObj->TryGetNumberField(TEXT("total_slots"), ValDbl)) Summary.TotalSlots = static_cast<int32>(FMath::RoundToInt(ValDbl));
				ShipStationSummaries.Add(MoveTemp(Summary));
			}
		}
	}

	if (PropDefs.IsEmpty())
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("SmartObject registry JSON contained 0 valid prop definitions");
		}
		return false;
	}
	return true;
}

bool FSpaceSmartObjectRegistry::LoadCoverPropsFromFile(const FString& InFilePath, FString* OutError)
{
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *InFilePath))
	{
		if (OutError != nullptr)
		{
			*OutError = FString::Printf(TEXT("Failed to read SmartObject cover props file: %s"), *InFilePath);
		}
		return false;
	}

	TSharedPtr<FJsonObject> ParsedRoot;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, ParsedRoot) || !ParsedRoot.IsValid())
	{
		if (OutError != nullptr)
		{
			*OutError = FString::Printf(TEXT("Failed to parse JSON in SmartObject cover props file: %s"), *InFilePath);
		}
		return false;
	}

	return LoadCoverPropsFromJsonObject(ParsedRoot, OutError);
}

bool FSpaceSmartObjectRegistry::LoadCoverPropsFromJsonObject(const TSharedPtr<FJsonObject>& InRoot, FString* OutError)
{
	if (!InRoot.IsValid())
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("Null JSON root object passed to FSpaceSmartObjectRegistry::LoadCoverPropsFromJsonObject");
		}
		return false;
	}

	const TSharedPtr<FJsonObject>* ClassifierPtr = nullptr;
	if (!InRoot->TryGetObjectField(TEXT("tactical_cover_prop_classifier"), ClassifierPtr)
		|| ClassifierPtr == nullptr || !ClassifierPtr->IsValid())
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("Cover props JSON missing 'tactical_cover_prop_classifier' object");
		}
		return false;
	}

	const TSharedPtr<FJsonObject>* FamiliesObjPtr = nullptr;
	if (!(*ClassifierPtr)->TryGetObjectField(TEXT("prop_families"), FamiliesObjPtr)
		|| FamiliesObjPtr == nullptr || !FamiliesObjPtr->IsValid())
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("Cover props JSON missing 'tactical_cover_prop_classifier.prop_families' object");
		}
		return false;
	}

	// Parse into local temporaries first so invalid input never corrupts loaded state.
	TArray<FSpacePropInteractionDef> ParsedDefs;
	TSet<FString> ParsedFamilies;
	TMap<FString, int32> ParsedPartMap;
	TMap<FString, int32> ParsedMeshMap;
	TMap<FString, int32> ParsedFamilyMap;
	int32 ParsedLowCount = 0;
	int32 ParsedHighCount = 0;

	TArray<TPair<FString, TSharedPtr<FJsonObject>>> SortedFamilies;
	SortedFamilies.Reserve((*FamiliesObjPtr)->Values.Num());
	for (const auto& Entry : (*FamiliesObjPtr)->Values)
	{
		if (Entry.Value.IsValid() && Entry.Value->Type == EJson::Object)
		{
			const TSharedPtr<FJsonObject> Obj = Entry.Value->AsObject();
			if (Obj.IsValid())
			{
				SortedFamilies.Emplace(FString(Entry.Key), Obj);
			}
		}
	}
	SortedFamilies.Sort([](const TPair<FString, TSharedPtr<FJsonObject>>& A, const TPair<FString, TSharedPtr<FJsonObject>>& B)
	{
		return A.Key < B.Key;
	});

	for (const TPair<FString, TSharedPtr<FJsonObject>>& FamilyPair : SortedFamilies)
	{
		const FString& FamilyKey = FamilyPair.Key;
		const TSharedPtr<FJsonObject>& FamilyObj = FamilyPair.Value;

		FString FamilyName = FamilyKey;
		FamilyObj->TryGetStringField(TEXT("family"), FamilyName);
		if (FamilyName.IsEmpty())
		{
			FamilyName = FamilyKey;
		}

		FString DefaultOverlay;
		FamilyObj->TryGetStringField(TEXT("default_cover_overlay"), DefaultOverlay);

		const TArray<TSharedPtr<FJsonValue>>* PropsArrPtr = nullptr;
		if (!FamilyObj->TryGetArrayField(TEXT("props"), PropsArrPtr) || PropsArrPtr == nullptr)
		{
			continue;
		}

		for (const TSharedPtr<FJsonValue>& PropVal : *PropsArrPtr)
		{
			if (!PropVal.IsValid() || PropVal->Type != EJson::Object)
			{
				continue;
			}
			const TSharedPtr<FJsonObject> PropObj = PropVal->AsObject();
			if (!PropObj.IsValid())
			{
				continue;
			}

			FString PartId;
			if (!PropObj->TryGetStringField(TEXT("part_id"), PartId) || PartId.IsEmpty())
			{
				continue;
			}

			FString OverlayStr = DefaultOverlay;
			PropObj->TryGetStringField(TEXT("cover_overlay"), OverlayStr);

			FString SlotKindName;
			FString ContextualAnimPath;
			const uint32 CoverMask = ParseCoverOverlayMask(OverlayStr, SlotKindName, ContextualAnimPath);
			if (CoverMask == ESpaceSmartSlotKind::None)
			{
				continue;
			}

			FSpacePropInteractionDef CoverDef;
			CoverDef.PartId = PartId;
			CoverDef.Family = FamilyName;
			CoverDef.VerticalSliceTier = 2;
			PropObj->TryGetStringField(TEXT("ue_static_mesh"), CoverDef.UEStaticMeshPath);
			PropObj->TryGetStringField(TEXT("source_ref"), CoverDef.SourceGlb);
			PropObj->TryGetStringField(TEXT("bounds_source"), CoverDef.BoundsSource);

			const TSharedPtr<FJsonObject>* BoundsObjPtr = nullptr;
			if (PropObj->TryGetObjectField(TEXT("mesh_bounds_local_m"), BoundsObjPtr)
				&& BoundsObjPtr != nullptr && BoundsObjPtr->IsValid())
			{
				ParseVec3ArrayField(*BoundsObjPtr, TEXT("min"), CoverDef.BoundsMinM);
				ParseVec3ArrayField(*BoundsObjPtr, TEXT("max"), CoverDef.BoundsMaxM);
				ParseVec3ArrayField(*BoundsObjPtr, TEXT("size"), CoverDef.BoundsSizeM);
			}

			double EffectiveHeightM = 1.0;
			PropObj->TryGetNumberField(TEXT("effective_cover_height_m"), EffectiveHeightM);
			if (!FMath::IsFinite(EffectiveHeightM))
			{
				EffectiveHeightM = 1.0;
			}

			double CoverWidthM = 1.0;
			PropObj->TryGetNumberField(TEXT("cover_width_m"), CoverWidthM);
			if (!FMath::IsFinite(CoverWidthM) || CoverWidthM <= 0.0)
			{
				CoverWidthM = 1.0;
			}

			int32 MaxOccupants = 1;
			double MaxOccupantsDbl = 1.0;
			if (PropObj->TryGetNumberField(TEXT("max_occupants"), MaxOccupantsDbl) && FMath::IsFinite(MaxOccupantsDbl))
			{
				MaxOccupants = FMath::RoundToInt(MaxOccupantsDbl);
			}
			const int32 OccCount = FMath::Clamp(MaxOccupants, 1, 8);

			FVector AnchorLocalM = FVector::ZeroVector;
			ParseVec3ArrayField(PropObj, TEXT("cover_anchor_local_m"), AnchorLocalM);

			FVector FacingLocalM(0.0, 1.0, 0.0);
			if (!ParseVec3ArrayField(PropObj, TEXT("cover_facing_local"), FacingLocalM) || FacingLocalM.IsNearlyZero())
			{
				FacingLocalM = FVector(0.0, 1.0, 0.0);
			}
			const FVector FacingUnit = FacingLocalM.GetSafeNormal();

			// Right-hand lateral tangent along cover face in prop-local XY (exact across both +Y and +X facings).
			FVector RightTangent(FacingUnit.Y, -FacingUnit.X, 0.0);
			if (!RightTangent.Normalize())
			{
				RightTangent = FVector(1.0, 0.0, 0.0);
			}

			bool bAllowPopup = false;
			PropObj->TryGetBoolField(TEXT("allow_popup_fire"), bAllowPopup);
			bool bAllowLeft = false;
			PropObj->TryGetBoolField(TEXT("allow_left_peek"), bAllowLeft);
			bool bAllowRight = false;
			PropObj->TryGetBoolField(TEXT("allow_right_peek"), bAllowRight);

			FVector LeftPeekLocalM = FVector::ZeroVector;
			const bool bHasLeftPeek = ParseVec3ArrayField(PropObj, TEXT("left_peek_local_m"), LeftPeekLocalM);
			FVector RightPeekLocalM = FVector::ZeroVector;
			const bool bHasRightPeek = ParseVec3ArrayField(PropObj, TEXT("right_peek_local_m"), RightPeekLocalM);
			FVector PopupPeekLocalM = FVector::ZeroVector;
			const bool bHasPopupPeek = ParseVec3ArrayField(PropObj, TEXT("popup_peek_local_m"), PopupPeekLocalM);

			// Space multi-occupant cover slots across the cover's usable width (0.50 m inside each outer edge).
			const double UsableSpanM = (OccCount > 1) ? FMath::Max(0.0, CoverWidthM - 1.0) : 0.0;
			CoverDef.Slots.Reserve(OccCount);

			for (int32 OccIdx = 0; OccIdx < OccCount; ++OccIdx)
			{
				const double SlotFrac = (OccCount > 1)
					? (static_cast<double>(OccIdx) / static_cast<double>(OccCount - 1)) - 0.5
					: 0.0;
				const FVector LateralOffsetM = RightTangent * (SlotFrac * UsableSpanM);

				FSpaceSmartObjectSlotDef CoverSlot;
				CoverSlot.SlotName = FString::Printf(TEXT("cover_slot_%d"), OccIdx);
				CoverSlot.SlotKindName = SlotKindName;
				CoverSlot.SlotKindMask = CoverMask;
				CoverSlot.ContextualAnimPath = ContextualAnimPath;
				CoverSlot.ActivityTags.Add(TEXT("CombatCover"));
				CoverSlot.ActivityTags.Add((CoverMask == ESpaceSmartSlotKind::CombatCoverLow)
					? TEXT("CombatCoverLow")
					: TEXT("CombatCoverHigh"));
				CoverSlot.EntryStandLocalM = AnchorLocalM + LateralOffsetM;
				CoverSlot.bHasSeatHip = false;
				CoverSlot.FacingLocal = FacingUnit;
				CoverSlot.bHasHandIK = false;
				CoverSlot.bAllowPlayer = true;
				CoverSlot.bAllowNpc = true;
				CoverSlot.VerticalSliceTier = 2;
				CoverSlot.EffectiveCoverHeightM = static_cast<float>(EffectiveHeightM);
				CoverSlot.CoverWidthM = static_cast<float>(CoverWidthM);
				CoverSlot.bAllowPopupFire = bAllowPopup && bHasPopupPeek;
				CoverSlot.bAllowLeftPeek = bAllowLeft && bHasLeftPeek;
				CoverSlot.bAllowRightPeek = bAllowRight && bHasRightPeek;
				CoverSlot.LeftPeekLocalM = LeftPeekLocalM;
				CoverSlot.RightPeekLocalM = RightPeekLocalM;
				CoverSlot.PopupPeekLocalM = bHasPopupPeek ? (PopupPeekLocalM + LateralOffsetM) : FVector::ZeroVector;

				CoverDef.Slots.Add(MoveTemp(CoverSlot));
			}

			const int32 CoverDefIdx = ParsedDefs.Add(MoveTemp(CoverDef));
			const FSpacePropInteractionDef& StoredCoverDef = ParsedDefs[CoverDefIdx];

			if (!StoredCoverDef.Family.IsEmpty())
			{
				ParsedFamilies.Add(StoredCoverDef.Family);
				const FString FamLower = StoredCoverDef.Family.ToLower();
				if (!ParsedFamilyMap.Contains(FamLower))
				{
					ParsedFamilyMap.Add(FamLower, CoverDefIdx);
				}
			}

			ParsedPartMap.Add(StoredCoverDef.PartId.ToLower(), CoverDefIdx);
			if (!StoredCoverDef.UEStaticMeshPath.IsEmpty())
			{
				ParsedMeshMap.Add(StoredCoverDef.UEStaticMeshPath.ToLower(), CoverDefIdx);
				const FString ShortMeshKey = ExtractShortPartKeyLower(StoredCoverDef.UEStaticMeshPath);
				if (!ShortMeshKey.IsEmpty() && !ParsedPartMap.Contains(ShortMeshKey))
				{
					ParsedPartMap.Add(ShortMeshKey, CoverDefIdx);
				}
			}

			if (CoverMask == ESpaceSmartSlotKind::CombatCoverLow)
			{
				++ParsedLowCount;
			}
			else if (CoverMask == ESpaceSmartSlotKind::CombatCoverHigh)
			{
				++ParsedHighCount;
			}
		}
	}

	if (ParsedDefs.IsEmpty())
	{
		if (OutError != nullptr)
		{
			*OutError = TEXT("Cover props JSON contained 0 valid tactical cover definitions");
		}
		return false;
	}

	// If reloading cover defs while live cover slots exist, prune stale live cover slots safely
	// without touching any live civilian slots!
	if (!CoverPropDefs.IsEmpty() && LiveSlotCounter > 0)
	{
		TArray<FBuildingKey> EmptyBuildings;
		for (TPair<FBuildingKey, TArray<int32>>& Pair : BuildingToSlots)
		{
			TArray<int32>& SlotIds = Pair.Value;
			for (int32 Idx = SlotIds.Num() - 1; Idx >= 0; --Idx)
			{
				const int32 LiveSlotId = SlotIds[Idx];
				if (LiveSlots.IsValidIndex(LiveSlotId)
					&& LiveSlots[LiveSlotId].bOccupied
					&& LiveSlots[LiveSlotId].bIsCoverSlot)
				{
					RemoveSlotInternal(LiveSlotId);
					SlotIds.RemoveAtSwap(Idx);
				}
			}
			if (SlotIds.IsEmpty())
			{
				EmptyBuildings.Add(Pair.Key);
			}
		}
		for (const FBuildingKey& EmptyKey : EmptyBuildings)
		{
			BuildingToSlots.Remove(EmptyKey);
			if (TSet<int32>* BldgSetPtr = SiteToBuildings.Find(EmptyKey.SiteKey))
			{
				BldgSetPtr->Remove(EmptyKey.BuildingId);
				if (BldgSetPtr->IsEmpty())
				{
					SiteToBuildings.Remove(EmptyKey.SiteKey);
				}
			}
		}
	}

	CoverPropDefs = MoveTemp(ParsedDefs);
	CoverDistinctFamilies = MoveTemp(ParsedFamilies);
	CoverPartIdLowerToDefIndex = MoveTemp(ParsedPartMap);
	CoverMeshPathLowerToDefIndex = MoveTemp(ParsedMeshMap);
	CoverFamilyLowerToDefIndex = MoveTemp(ParsedFamilyMap);
	CoverLowPropCounter = ParsedLowCount;
	CoverHighPropCounter = ParsedHighCount;
	return true;
}

FIntPoint FSpaceSmartObjectRegistry::WorldToGridCell(const FVector& WorldPosCm)
{
	return FIntPoint(
		FMath::FloorToInt(WorldPosCm.X / SpatialCellSizeCm),
		FMath::FloorToInt(WorldPosCm.Y / SpatialCellSizeCm));
}

int32 FSpaceSmartObjectRegistry::ResolvePropDefIndex(const FString& PropKindOrAsset) const
{
	if (PropKindOrAsset.IsEmpty())
	{
		return INDEX_NONE;
	}

	const FString RawLower = PropKindOrAsset.TrimStartAndEnd().ToLower();
	if (const int32* ExactPart = PartIdLowerToDefIndex.Find(RawLower))
	{
		return *ExactPart;
	}
	if (const int32* ExactMesh = MeshPathLowerToDefIndex.Find(RawLower))
	{
		return *ExactMesh;
	}

	const FString ShortKey = ExtractShortPartKeyLower(PropKindOrAsset);
	if (!ShortKey.IsEmpty())
	{
		if (const int32* ShortPart = PartIdLowerToDefIndex.Find(ShortKey))
		{
			return *ShortPart;
		}
		if (const int32* FamilyMatch = FamilyLowerToDefIndex.Find(ShortKey))
		{
			return *FamilyMatch;
		}
	}

	if (const int32* ExactFamily = FamilyLowerToDefIndex.Find(RawLower))
	{
		return *ExactFamily;
	}
	return INDEX_NONE;
}

const FSpacePropInteractionDef* FSpaceSmartObjectRegistry::FindPropDef(const FString& PropKindOrAsset) const
{
	const int32 DefIdx = ResolvePropDefIndex(PropKindOrAsset);
	return PropDefs.IsValidIndex(DefIdx) ? &PropDefs[DefIdx] : nullptr;
}

int32 FSpaceSmartObjectRegistry::ResolveCoverPropDefIndex(const FString& PropKindOrAsset) const
{
	if (PropKindOrAsset.IsEmpty() || CoverPropDefs.IsEmpty())
	{
		return INDEX_NONE;
	}

	const FString RawLower = PropKindOrAsset.TrimStartAndEnd().ToLower();
	if (const int32* ExactPart = CoverPartIdLowerToDefIndex.Find(RawLower))
	{
		return *ExactPart;
	}
	if (const int32* ExactMesh = CoverMeshPathLowerToDefIndex.Find(RawLower))
	{
		return *ExactMesh;
	}

	const FString ShortKey = ExtractShortPartKeyLower(PropKindOrAsset);
	if (!ShortKey.IsEmpty())
	{
		if (const int32* ShortPart = CoverPartIdLowerToDefIndex.Find(ShortKey))
		{
			return *ShortPart;
		}
		if (const int32* FamilyMatch = CoverFamilyLowerToDefIndex.Find(ShortKey))
		{
			return *FamilyMatch;
		}
	}

	if (const int32* ExactFamily = CoverFamilyLowerToDefIndex.Find(RawLower))
	{
		return *ExactFamily;
	}
	return INDEX_NONE;
}

const FSpacePropInteractionDef* FSpaceSmartObjectRegistry::FindCoverPropDef(const FString& PropKindOrAsset) const
{
	const int32 CoverDefIdx = ResolveCoverPropDefIndex(PropKindOrAsset);
	return CoverPropDefs.IsValidIndex(CoverDefIdx) ? &CoverPropDefs[CoverDefIdx] : nullptr;
}

const FSpacePropInteractionDef* FSpaceSmartObjectRegistry::ResolveLivePropDef(const FLiveSlot& LiveSlot) const
{
	const TArray<FSpacePropInteractionDef>& TargetDefs = LiveSlot.bIsCoverSlot ? CoverPropDefs : PropDefs;
	return TargetDefs.IsValidIndex(LiveSlot.PropDefIndex) ? &TargetDefs[LiveSlot.PropDefIndex] : nullptr;
}

int32 FSpaceSmartObjectRegistry::RegisterSlotsForPropDef(
	const FName SiteKey,
	const int32 BuildingId,
	const int32 DefIdx,
	const bool bIsCoverDef,
	const FTransform& InstanceWorldCm,
	const bool bModularYMirror,
	const int32 OnlySlot,
	const bool bPlayerOnly)
{
	const TArray<FSpacePropInteractionDef>& TargetDefs = bIsCoverDef ? CoverPropDefs : PropDefs;
	if (!TargetDefs.IsValidIndex(DefIdx))
	{
		return 0;
	}

	const FSpacePropInteractionDef& PropDef = TargetDefs[DefIdx];
	const int32 NumSlotDefs = PropDef.Slots.Num();
	if (NumSlotDefs <= 0 || (OnlySlot != INDEX_NONE && !PropDef.Slots.IsValidIndex(OnlySlot)))
	{
		return 0;
	}

	const FBuildingKey BldgKey{ SiteKey, BuildingId };
	TArray<int32>& BldgSlotList = BuildingToSlots.FindOrAdd(BldgKey);
	BldgSlotList.Reserve(BldgSlotList.Num() + NumSlotDefs);
	SiteToBuildings.FindOrAdd(SiteKey).Add(BuildingId);

	TArray<int32, TInlineAllocator<8>> SpawnedSlotIds;
	SpawnedSlotIds.Reserve(NumSlotDefs);

	for (int32 LocalSlotIdx = 0; LocalSlotIdx < NumSlotDefs; ++LocalSlotIdx)
	{
		if (OnlySlot != INDEX_NONE && LocalSlotIdx != OnlySlot) { continue; }
		const FSpaceSmartObjectSlotDef& SlotDef = PropDef.Slots[LocalSlotIdx];

		int32 AllocatedSlotId = INDEX_NONE;
		if (!FreeSlotIndices.IsEmpty())
		{
			AllocatedSlotId = FreeSlotIndices.Pop();
		}
		else
		{
			AllocatedSlotId = LiveSlots.AddDefaulted();
		}

		FLiveSlot& LiveSlot = LiveSlots[AllocatedSlotId];
		LiveSlot.bOccupied = true;
		LiveSlot.bIsCoverSlot = bIsCoverDef;
		LiveSlot.bPlayerOnly = bPlayerOnly;
		LiveSlot.bNpcOnly = false;
		LiveSlot.PropDefIndex = DefIdx;
		LiveSlot.SlotDefIndex = LocalSlotIdx;
		LiveSlot.SiteKey = SiteKey;
		LiveSlot.BuildingId = BuildingId;
		LiveSlot.SlotKindMask = SlotDef.SlotKindMask;

		const FVector FacingLocalUE = LocalFacingToUE(SlotDef.FacingLocal, bModularYMirror);
		const FVector FacingWorldVec = InstanceWorldCm.TransformVectorNoScale(FacingLocalUE).GetSafeNormal();
		LiveSlot.FacingWorld = FacingWorldVec.IsNearlyZero()
			? InstanceWorldCm.GetUnitAxis(EAxis::X)
			: FacingWorldVec;

		// Preserve full human body standoff clearance when Tier 2 prop calibration scales a prop down (< 1.0):
		// the mesh bounds shrink with InstanceScale3D, while a 1.78 m MetaHuman's body radius & arms do not!
		const FVector InstanceScale = InstanceWorldCm.GetScale3D();
		const double AbsScaleX = FMath::Max(FMath::Abs(InstanceScale.X), 0.01);
		const double AbsScaleY = FMath::Max(FMath::Abs(InstanceScale.Y), 0.01);
		const bool bHasHorizontalDownscale = (AbsScaleX < 0.995 || AbsScaleY < 0.995);
		const bool bHasValidBounds = PropDef.BoundsSizeM.X > 0.01 && PropDef.BoundsSizeM.Y > 0.01;

		FVector AdjustedEntryLocalM = SlotDef.EntryStandLocalM;
		if (bHasHorizontalDownscale && bHasValidBounds)
		{
			const FVector ClampedOnBounds(
				FMath::Clamp(SlotDef.EntryStandLocalM.X, PropDef.BoundsMinM.X, PropDef.BoundsMaxM.X),
				FMath::Clamp(SlotDef.EntryStandLocalM.Y, PropDef.BoundsMinM.Y, PropDef.BoundsMaxM.Y),
				SlotDef.EntryStandLocalM.Z);
			const FVector RawOutsideM = SlotDef.EntryStandLocalM - ClampedOnBounds;
			const double RawOutsideHorizM = FVector2D(RawOutsideM.X, RawOutsideM.Y).Size();
			if (RawOutsideHorizM > 0.05)
			{
				const double MinClearM = bIsCoverDef
					? 0.48
					: (!SlotDef.bHasSeatHip ? 0.56 : RawOutsideHorizM);
				const double WantClearM = FMath::Max(RawOutsideHorizM, MinClearM);
				const FVector2D OutDir(RawOutsideM.X / RawOutsideHorizM, RawOutsideM.Y / RawOutsideHorizM);
				// Divide desired world-space clearance by axis scale so TransformPosition yields exact world clearance!
				AdjustedEntryLocalM.X = ClampedOnBounds.X + (OutDir.X * WantClearM) / AbsScaleX;
				AdjustedEntryLocalM.Y = ClampedOnBounds.Y + (OutDir.Y * WantClearM) / AbsScaleY;
			}
		}

		const FVector EntryLocalCm = LocalMetersToUECm(AdjustedEntryLocalM, bModularYMirror);
		LiveSlot.EntryStandWorldCm = InstanceWorldCm.TransformPosition(EntryLocalCm);

		LiveSlot.bHasSeatHip = SlotDef.bHasSeatHip;
		if (SlotDef.bHasSeatHip)
		{
			const FVector SeatLocalCm = LocalMetersToUECm(SlotDef.SeatHipLocalM, bModularYMirror);
			FVector SeatWorldCm = InstanceWorldCm.TransformPosition(SeatLocalCm);
			// Compensate horizontal backrest/planter-wall depth shrink on scaled chairs/benches/sofas so
			// seated MetaHumans never clip backward into backrests (SeatHip Z preserves exact calibrated seat height!).
			const bool bIsLieBunk = (SlotDef.SlotKindMask == ESpaceSmartSlotKind::LieBunkSleep);
			if (bHasHorizontalDownscale && !bIsLieBunk)
			{
				const double FacingAxisScale = FMath::Abs(SlotDef.FacingLocal.X) * AbsScaleX
					+ FMath::Abs(SlotDef.FacingLocal.Y) * AbsScaleY;
				if (FacingAxisScale > 0.05 && FacingAxisScale < 0.995)
				{
					const double BackrestCompCm = FMath::Clamp((1.0 - FacingAxisScale) * 20.0, 0.0, 6.0);
					SeatWorldCm += LiveSlot.FacingWorld * BackrestCompCm;
				}
			}
			LiveSlot.SeatHipWorldCm = SeatWorldCm;
		}
		else
		{
			LiveSlot.SeatHipWorldCm = FVector::ZeroVector;
		}

		LiveSlot.bHasHandIK = SlotDef.bHasHandIK;
		if (SlotDef.bHasHandIK)
		{
			const FVector HandLocalCm = LocalMetersToUECm(SlotDef.HandIKTargetLocalM, bModularYMirror);
			LiveSlot.HandIKTargetWorldCm = InstanceWorldCm.TransformPosition(HandLocalCm);
		}
		else
		{
			LiveSlot.HandIKTargetWorldCm = FVector::ZeroVector;
		}

		if (bIsCoverDef)
		{
			LiveSlot.LeftPeekWorldCm = SlotDef.bAllowLeftPeek
				? InstanceWorldCm.TransformPosition(LocalMetersToUECm(SlotDef.LeftPeekLocalM, bModularYMirror))
				: FVector::ZeroVector;
			LiveSlot.RightPeekWorldCm = SlotDef.bAllowRightPeek
				? InstanceWorldCm.TransformPosition(LocalMetersToUECm(SlotDef.RightPeekLocalM, bModularYMirror))
				: FVector::ZeroVector;
			LiveSlot.PopupPeekWorldCm = SlotDef.bAllowPopupFire
				? InstanceWorldCm.TransformPosition(LocalMetersToUECm(SlotDef.PopupPeekLocalM, bModularYMirror))
				: FVector::ZeroVector;
		}
		else
		{
			LiveSlot.LeftPeekWorldCm = FVector::ZeroVector;
			LiveSlot.RightPeekWorldCm = FVector::ZeroVector;
			LiveSlot.PopupPeekWorldCm = FVector::ZeroVector;
		}

		LiveSlot.PartnerSlotIds.Reset();
		LiveSlot.ClaimantId = INDEX_NONE;
		LiveSlot.ClaimHandle = INDEX_NONE;

		LiveSlot.GridCell = WorldToGridCell(LiveSlot.EntryStandWorldCm);
		SpatialGrid.FindOrAdd(LiveSlot.GridCell).Add(AllocatedSlotId);

		BldgSlotList.Add(AllocatedSlotId);
		SpawnedSlotIds.Add(AllocatedSlotId);
		++LiveSlotCounter;
	}

	// A single embedded workstation cannot have partners on absent seats.
	if (OnlySlot != INDEX_NONE) { return SpawnedSlotIds.Num(); }

	// Resolve paired conversation / shared-prop partner_slots within this prop instance.
	for (int32 LocalSlotIdx = 0; LocalSlotIdx < NumSlotDefs; ++LocalSlotIdx)
	{
		const FSpaceSmartObjectSlotDef& SlotDef = PropDef.Slots[LocalSlotIdx];
		if (SlotDef.PartnerSlotNames.IsEmpty())
		{
			continue;
		}
		FLiveSlot& LiveSlot = LiveSlots[SpawnedSlotIds[LocalSlotIdx]];
		LiveSlot.PartnerSlotIds.Reserve(SlotDef.PartnerSlotNames.Num());
		for (const FString& PartnerName : SlotDef.PartnerSlotNames)
		{
			for (int32 CandidateIdx = 0; CandidateIdx < NumSlotDefs; ++CandidateIdx)
			{
				if (CandidateIdx != LocalSlotIdx
					&& PropDef.Slots[CandidateIdx].SlotName.Equals(PartnerName, ESearchCase::IgnoreCase))
				{
					LiveSlot.PartnerSlotIds.AddUnique(SpawnedSlotIds[CandidateIdx]);
					break;
				}
			}
		}
	}

	return NumSlotDefs;
}

int32 FSpaceSmartObjectRegistry::RegisterSitePropSlot(const FName SiteKey, int32 BuildingId,
	const FString& Part, const FString& SlotName, const FTransform& InstanceWorldCm, bool bModularYMirror)
{
	const int32 Def = ResolvePropDefIndex(Part);
	if (!PropDefs.IsValidIndex(Def) || SlotName.IsEmpty()) { return 0; }
	const int32 OnlySlot = PropDefs[Def].Slots.IndexOfByPredicate(
		[&SlotName](const auto& Slot) { return Slot.SlotName == SlotName; });
	if (OnlySlot == INDEX_NONE) { return 0; }
	return RegisterSlotsForPropDef(SiteKey, BuildingId, Def, false, InstanceWorldCm, bModularYMirror, OnlySlot);
}

int32 FSpaceSmartObjectRegistry::RegisterFittedSlot(const FName SiteKey, const FString& Part, const FString& SlotName, const FFitted& Fit)
{
	if (Fit.EntryCm.ContainsNaN() || Fit.HipCm.ContainsNaN() || Fit.FacingWorld.ContainsNaN()
		|| RegisterSitePropSlot(SiteKey, INDEX_NONE, Part, SlotName, FTransform(Fit.EntryCm), false) != 1) { return INDEX_NONE; }
	const int32 Id = BuildingToSlots.FindChecked(FBuildingKey{SiteKey, INDEX_NONE}).Last();
	FLiveSlot& Slot = LiveSlots[Id];
	if (TArray<int32>* Bucket = SpatialGrid.Find(Slot.GridCell))
	{
		Bucket->RemoveSingleSwap(Id);
		if (Bucket->IsEmpty()) { SpatialGrid.Remove(Slot.GridCell); }
	}
	Slot.EntryStandWorldCm = Fit.EntryCm;
	Slot.SeatHipWorldCm = Fit.bSeat ? Fit.HipCm : FVector::ZeroVector;
	Slot.bHasSeatHip = Fit.bSeat;
	Slot.FacingWorld = Fit.FacingWorld.GetSafeNormal(UE_SMALL_NUMBER, Slot.FacingWorld);
	Slot.bNpcOnly = !Fit.bSeat; // the shops have their own way of serving the player
	Slot.bHasHandIK = false;
	Slot.HandIKTargetWorldCm = FVector::ZeroVector;
	Slot.GridCell = WorldToGridCell(Slot.EntryStandWorldCm);
	SpatialGrid.FindOrAdd(Slot.GridCell).Add(Id);
	return Id;
}

int32 FSpaceSmartObjectRegistry::RegisterSitePropInstance(
	const FName SiteKey,
	const int32 BuildingId,
	const FString& PropKindOrAsset,
	const FTransform& InstanceWorldCm,
	const bool bModularYMirror,
	const bool bPlayerOnly)
{
	int32 TotalRegistered = 0;

	const int32 CivilianDefIdx = ResolvePropDefIndex(PropKindOrAsset);
	if (PropDefs.IsValidIndex(CivilianDefIdx))
	{
		TotalRegistered += RegisterSlotsForPropDef(
			SiteKey, BuildingId, CivilianDefIdx, /*bIsCoverDef=*/false, InstanceWorldCm, bModularYMirror, INDEX_NONE, bPlayerOnly);
	}

	const int32 CoverDefIdx = ResolveCoverPropDefIndex(PropKindOrAsset);
	if (CoverPropDefs.IsValidIndex(CoverDefIdx))
	{
		TotalRegistered += RegisterSlotsForPropDef(
			SiteKey, BuildingId, CoverDefIdx, /*bIsCoverDef=*/true, InstanceWorldCm, bModularYMirror, INDEX_NONE, bPlayerOnly);
	}

	return TotalRegistered;
}

void FSpaceSmartObjectRegistry::RemoveSlotInternal(const int32 SlotIndex)
{
	if (!LiveSlots.IsValidIndex(SlotIndex))
	{
		return;
	}

	FLiveSlot& TargetSlot = LiveSlots[SlotIndex];
	if (!TargetSlot.bOccupied)
	{
		return;
	}

	if (TargetSlot.ClaimHandle != INDEX_NONE)
	{
		if (ClaimHandleToSlotIndex.Remove(TargetSlot.ClaimHandle) > 0)
		{
			ActiveClaimCounter = FMath::Max(0, ActiveClaimCounter - 1);
		}
	}

	if (TArray<int32>* BucketPtr = SpatialGrid.Find(TargetSlot.GridCell))
	{
		const int32 BucketIdx = BucketPtr->Find(SlotIndex);
		if (BucketIdx != INDEX_NONE)
		{
			BucketPtr->RemoveAtSwap(BucketIdx);
		}
		if (BucketPtr->IsEmpty())
		{
			SpatialGrid.Remove(TargetSlot.GridCell);
		}
	}

	TargetSlot.bOccupied = false;
	TargetSlot.bIsCoverSlot = false;
	TargetSlot.Room = ERoom::NotAsked;
	TargetSlot.PropDefIndex = INDEX_NONE;
	TargetSlot.SlotDefIndex = INDEX_NONE;
	TargetSlot.SiteKey = NAME_None;
	TargetSlot.BuildingId = INDEX_NONE;
	TargetSlot.SlotKindMask = ESpaceSmartSlotKind::None;
	TargetSlot.LeftPeekWorldCm = FVector::ZeroVector;
	TargetSlot.RightPeekWorldCm = FVector::ZeroVector;
	TargetSlot.PopupPeekWorldCm = FVector::ZeroVector;
	TargetSlot.PartnerSlotIds.Reset();
	TargetSlot.ClaimantId = INDEX_NONE;
	TargetSlot.ClaimHandle = INDEX_NONE;

	FreeSlotIndices.Add(SlotIndex);
	LiveSlotCounter = FMath::Max(0, LiveSlotCounter - 1);
}

int32 FSpaceSmartObjectRegistry::UnregisterBuilding(const FName SiteKey, const int32 BuildingId)
{
	const FBuildingKey BldgKey{ SiteKey, BuildingId };
	TArray<int32> SlotIdsToRemove;
	if (!BuildingToSlots.RemoveAndCopyValue(BldgKey, SlotIdsToRemove))
	{
		return 0;
	}

	if (TSet<int32>* BldgSetPtr = SiteToBuildings.Find(SiteKey))
	{
		BldgSetPtr->Remove(BuildingId);
		if (BldgSetPtr->IsEmpty())
		{
			SiteToBuildings.Remove(SiteKey);
		}
	}

	int32 RemovedCount = 0;
	for (const int32 SlotId : SlotIdsToRemove)
	{
		if (LiveSlots.IsValidIndex(SlotId) && LiveSlots[SlotId].bOccupied)
		{
			RemoveSlotInternal(SlotId);
			++RemovedCount;
		}
	}
	return RemovedCount;
}

int32 FSpaceSmartObjectRegistry::UnregisterSite(const FName SiteKey)
{
	TSet<int32> BldgIdSet;
	if (!SiteToBuildings.RemoveAndCopyValue(SiteKey, BldgIdSet))
	{
		return 0;
	}

	int32 TotalRemoved = 0;
	for (const int32 BldgId : BldgIdSet)
	{
		const FBuildingKey BldgKey{ SiteKey, BldgId };
		TArray<int32> SlotIdsToRemove;
		if (BuildingToSlots.RemoveAndCopyValue(BldgKey, SlotIdsToRemove))
		{
			for (const int32 SlotId : SlotIdsToRemove)
			{
				if (LiveSlots.IsValidIndex(SlotId) && LiveSlots[SlotId].bOccupied)
				{
					RemoveSlotInternal(SlotId);
					++TotalRemoved;
				}
			}
		}
	}
	return TotalRemoved;
}

int32 FSpaceSmartObjectRegistry::MoveAttachedSite(const FName SiteKey, const FTransform& Was, const FTransform& Now)
{
	const TSet<int32>* Buildings = SiteToBuildings.Find(SiteKey);
	if (!Buildings || !Was.IsValid() || !Now.IsValid()) { return 0; }
	const auto Move = [&Was,&Now](FVector& Point)
	{
		Point = Now.TransformPosition(Was.InverseTransformPosition(Point));
	};
	const FQuat Rotation = Now.GetRotation()*Was.GetRotation().Inverse();
	int32 Count = 0;
	for (const int32 Building : *Buildings)
	{
		const auto* Ids = BuildingToSlots.Find(FBuildingKey{SiteKey,Building});
		if (!Ids) { continue; }
		for (const int32 Id : *Ids)
		{
			if (!LiveSlots.IsValidIndex(Id)) { continue; }
			auto& Slot = LiveSlots[Id];
			if (!Slot.bOccupied || Slot.SiteKey!=SiteKey) { continue; }
			Move(Slot.EntryStandWorldCm);
			Slot.FacingWorld = Rotation.RotateVector(Slot.FacingWorld).GetSafeNormal();
			if (Slot.bHasSeatHip) { Move(Slot.SeatHipWorldCm); }
			if (Slot.bHasHandIK) { Move(Slot.HandIKTargetWorldCm); }
			if (Slot.bIsCoverSlot)
			{
				const auto* Def = ResolveLivePropDef(Slot);
				if (Def && Def->Slots.IsValidIndex(Slot.SlotDefIndex))
				{
					const auto& Nodes = Def->Slots[Slot.SlotDefIndex];
					if (Nodes.bAllowLeftPeek) { Move(Slot.LeftPeekWorldCm); }
					if (Nodes.bAllowRightPeek) { Move(Slot.RightPeekWorldCm); }
					if (Nodes.bAllowPopupFire) { Move(Slot.PopupPeekWorldCm); }
				}
			}
			const FIntPoint Cell = WorldToGridCell(Slot.EntryStandWorldCm);
			if (Cell!=Slot.GridCell)
			{
				if (auto* Previous = SpatialGrid.Find(Slot.GridCell))
				{
					Previous->RemoveSingleSwap(Id,EAllowShrinking::No);
					if (Previous->IsEmpty()) { SpatialGrid.Remove(Slot.GridCell); }
				}
				SpatialGrid.FindOrAdd(Cell).Add(Id);
				Slot.GridCell = Cell;
			}
			++Count;
		}
	}
	return Count;
}

bool FSpaceSmartObjectRegistry::HasFreePartnerSlot(const FLiveSlot& LiveSlot) const
{
	for (const int32 PartnerId : LiveSlot.PartnerSlotIds)
	{
		if (LiveSlots.IsValidIndex(PartnerId)
			&& LiveSlots[PartnerId].bOccupied
			&& LiveSlots[PartnerId].ClaimantId == INDEX_NONE)
		{
			return true;
		}
	}
	return false;
}

int32 FSpaceSmartObjectRegistry::PickBestPartnerSlot(const FLiveSlot& LiveSlot) const
{
	int32 FirstLivePartner = INDEX_NONE;
	for (const int32 PartnerId : LiveSlot.PartnerSlotIds)
	{
		if (!LiveSlots.IsValidIndex(PartnerId) || !LiveSlots[PartnerId].bOccupied)
		{
			continue;
		}
		if (LiveSlots[PartnerId].ClaimantId == INDEX_NONE)
		{
			return PartnerId;
		}
		if (FirstLivePartner == INDEX_NONE)
		{
			FirstLivePartner = PartnerId;
		}
	}
	return FirstLivePartner;
}

void FSpaceSmartObjectRegistry::PopulateClaimPayload(const int32 SlotIndex, FSpaceSmartObjectClaim& OutClaim) const
{
	const FLiveSlot& LiveSlot = LiveSlots[SlotIndex];
	const FSpacePropInteractionDef* PropDefPtr = ResolveLivePropDef(LiveSlot);
	if (PropDefPtr == nullptr || !PropDefPtr->Slots.IsValidIndex(LiveSlot.SlotDefIndex))
	{
		OutClaim = FSpaceSmartObjectClaim();
		return;
	}
	const FSpacePropInteractionDef& PropDef = *PropDefPtr;
	const FSpaceSmartObjectSlotDef& SlotDef = PropDef.Slots[LiveSlot.SlotDefIndex];

	OutClaim.ClaimHandle = LiveSlot.ClaimHandle;
	OutClaim.SlotId = SlotIndex;
	OutClaim.PartnerSlotIds = LiveSlot.PartnerSlotIds;
	OutClaim.PartnerSlotId = PickBestPartnerSlot(LiveSlot);
	OutClaim.SiteKey = LiveSlot.SiteKey;
	OutClaim.BuildingId = LiveSlot.BuildingId;
	OutClaim.PartId = PropDef.PartId;
	OutClaim.Family = PropDef.Family;
	OutClaim.SlotName = SlotDef.SlotName;
	OutClaim.SlotKindMask = LiveSlot.SlotKindMask;
	OutClaim.ContextualAnimPath = SlotDef.ContextualAnimPath;
	OutClaim.EntryStandWorldCm = LiveSlot.EntryStandWorldCm;
	OutClaim.SeatHipWorldCm = LiveSlot.SeatHipWorldCm;
	OutClaim.bHasSeatHip = LiveSlot.bHasSeatHip;
	OutClaim.FacingWorld = LiveSlot.FacingWorld;
	OutClaim.HandIKTargetWorldCm = LiveSlot.HandIKTargetWorldCm;
	OutClaim.bHasHandIK = LiveSlot.bHasHandIK;
	OutClaim.ActivityTags = SlotDef.ActivityTags;
	OutClaim.HeldPropPool = SlotDef.HeldPropPool;
	OutClaim.bAllowPlayer = SlotDef.bAllowPlayer;
	OutClaim.bAllowNpc = SlotDef.bAllowNpc && !LiveSlot.bPlayerOnly;
	OutClaim.VerticalSliceTier = SlotDef.VerticalSliceTier;
	OutClaim.EffectiveCoverHeightM = SlotDef.EffectiveCoverHeightM;
	OutClaim.CoverWidthM = SlotDef.CoverWidthM;
	OutClaim.bAllowPopupFire = SlotDef.bAllowPopupFire;
	OutClaim.bAllowLeftPeek = SlotDef.bAllowLeftPeek;
	OutClaim.bAllowRightPeek = SlotDef.bAllowRightPeek;
	OutClaim.LeftPeekWorldCm = LiveSlot.LeftPeekWorldCm;
	OutClaim.RightPeekWorldCm = LiveSlot.RightPeekWorldCm;
	OutClaim.PopupPeekWorldCm = LiveSlot.PopupPeekWorldCm;
}

void FSpaceSmartObjectRegistry::VisitOpenSlots(const FVector& NpcWorldCm, const float MaxRadiusM,
	const uint32 KindMask, const bool bForPlayer, TFunctionRef<void(int32, double)> Visit) const
{
	if (MaxRadiusM <= 0.f || KindMask == ESpaceSmartSlotKind::None) { return; }
	const double MaxRadiusCm = static_cast<double>(MaxRadiusM) * 100.0;
	const double MaxRadiusCmSq = MaxRadiusCm * MaxRadiusCm;

	const FIntPoint MinCell = WorldToGridCell(NpcWorldCm - FVector(MaxRadiusCm, MaxRadiusCm, 0.0));
	const FIntPoint MaxCell = WorldToGridCell(NpcWorldCm + FVector(MaxRadiusCm, MaxRadiusCm, 0.0));

	for (int32 CellX = MinCell.X; CellX <= MaxCell.X; ++CellX)
	{
		for (int32 CellY = MinCell.Y; CellY <= MaxCell.Y; ++CellY)
		{
			const TArray<int32>* BucketPtr = SpatialGrid.Find(FIntPoint(CellX, CellY));
			if (BucketPtr == nullptr)
			{
				continue;
			}

			for (const int32 CandidateSlotId : *BucketPtr)
			{
				if (!LiveSlots.IsValidIndex(CandidateSlotId))
				{
					continue;
				}
				const FLiveSlot& Candidate = LiveSlots[CandidateSlotId];
				if (!Candidate.bOccupied || Candidate.ClaimantId != INDEX_NONE || (!bForPlayer && Candidate.Room == ERoom::Blocked))
				{
					continue;
				}
				if ((Candidate.SlotKindMask & KindMask) == 0u)
				{
					continue;
				}

				const FSpacePropInteractionDef* CandidatePropDef = ResolveLivePropDef(Candidate);
				if (CandidatePropDef == nullptr || !CandidatePropDef->Slots.IsValidIndex(Candidate.SlotDefIndex))
				{
					continue;
				}
				const FSpaceSmartObjectSlotDef& CandidateDef = CandidatePropDef->Slots[Candidate.SlotDefIndex];
				if (bForPlayer ? (Candidate.bNpcOnly || !CandidateDef.bAllowPlayer) : (Candidate.bPlayerOnly || !CandidateDef.bAllowNpc))
				{
					continue;
				}

				const double DistSq = FVector::DistSquared(NpcWorldCm, Candidate.EntryStandWorldCm);
				if (DistSq > MaxRadiusCmSq)
				{
					continue;
				}

				// Nobody walks through the shut side of a parked tram to a seat: only who is put there sits there.
				if (!bForPlayer && Room && CandidatePropDef->Family == TEXT("transit_vehicle")) { continue; }
				Visit(CandidateSlotId, DistSq);
			}
		}
	}

}

bool FSpaceSmartObjectRegistry::ClaimNearestSlot(
	const FVector& NpcWorldCm,
	const float MaxRadiusM,
	const uint32 KindMask,
	const int32 ClaimantId,
	FSpaceSmartObjectClaim& OutClaim,
	const bool bForPlayer,
	const bool bPreferPairedFree)
{
	OutClaim = FSpaceSmartObjectClaim();
	if (MaxRadiusM <= 0.0f || KindMask == ESpaceSmartSlotKind::None || ClaimantId == INDEX_NONE)
	{
		return false;
	}

	const double MaxRadiusCm = static_cast<double>(MaxRadiusM) * 100.0;
	const double MaxRadiusCmSq = MaxRadiusCm * MaxRadiusCm;

	int32 BestAnyIdx = INDEX_NONE;
	double BestAnyDistSq = MaxRadiusCmSq + 1.0;

	int32 BestPairedIdx = INDEX_NONE;
	double BestPairedDistSq = MaxRadiusCmSq + 1.0;

	VisitOpenSlots(NpcWorldCm, MaxRadiusM, KindMask, bForPlayer, [&](const int32 CandidateSlotId, const double DistSq)
	{
		const FLiveSlot& Candidate = LiveSlots[CandidateSlotId];
		if (DistSq < BestAnyDistSq || (DistSq == BestAnyDistSq && (BestAnyIdx == INDEX_NONE || CandidateSlotId < BestAnyIdx)))
		{
			BestAnyDistSq = DistSq;
			BestAnyIdx = CandidateSlotId;
		}

		if (bPreferPairedFree && HasFreePartnerSlot(Candidate))
		{
			if (DistSq < BestPairedDistSq || (DistSq == BestPairedDistSq && (BestPairedIdx == INDEX_NONE || CandidateSlotId < BestPairedIdx)))
			{
				BestPairedDistSq = DistSq;
				BestPairedIdx = CandidateSlotId;
			}
		}
	});

	const int32 ChosenSlotId = (bPreferPairedFree && BestPairedIdx != INDEX_NONE) ? BestPairedIdx : BestAnyIdx;
	if (ChosenSlotId == INDEX_NONE)
	{
		return false;
	}

	if (ClaimSlotById(ChosenSlotId, ClaimantId, OutClaim, bForPlayer)) { return true; }
	// (Found to be blocked just now, it is out of the next search: the nearest one with room is what is wanted.)
	return LiveSlots[ChosenSlotId].Room == ERoom::Blocked && !bForPlayer && ClaimNearestSlot(NpcWorldCm, MaxRadiusM, KindMask, ClaimantId, OutClaim, bForPlayer, bPreferPairedFree);
}

bool FSpaceSmartObjectRegistry::HasRoom(const int32 SlotId)
{
	if (!LiveSlots.IsValidIndex(SlotId) || !LiveSlots[SlotId].bOccupied) { return false; }
	FLiveSlot& Slot = LiveSlots[SlotId];
	if (Slot.Room == ERoom::NotAsked && Room && !Slot.bIsCoverSlot)
	{
		FSpaceSmartObjectClaim Place;
		PopulateClaimPayload(SlotId, Place);
		const FVector Was = Place.EntryStandWorldCm;
		const TOptional<bool> Says = Room(Place, [&](const FVector& At)
		{
			// Somebody else's place, given out or not.
			bool bTaken = false;
			const FIntPoint Low = WorldToGridCell(At-FVector(65., 65., 0.)), High = WorldToGridCell(At+FVector(65., 65., 0.));
			for (int32 X = Low.X; X <= High.X; ++X) { for (int32 Y = Low.Y; Y <= High.Y; ++Y)
			{
				const TArray<int32>* Near = SpatialGrid.Find(FIntPoint(X, Y));
				bTaken |= Near && Near->ContainsByPredicate([&](const int32 Id) { return Id != SlotId && !LiveSlots[Id].bIsCoverSlot && LiveSlots[Id].Room != ERoom::Blocked && FVector::DistSquared(LiveSlots[Id].EntryStandWorldCm, At) < 65.*65.; });
			} }
			return bTaken;
		});
		if (!Says.IsSet()) { return true; }
		Slot.Room = Says.GetValue() ? ERoom::Free : ERoom::Blocked;
		if (Says.GetValue() && !Place.EntryStandWorldCm.Equals(Was, .1))
		{
			if (TArray<int32>* Bucket = SpatialGrid.Find(Slot.GridCell)) { Bucket->RemoveSingleSwap(SlotId); if (Bucket->IsEmpty()) { SpatialGrid.Remove(Slot.GridCell); } }
			Slot.EntryStandWorldCm = Place.EntryStandWorldCm; Slot.HandIKTargetWorldCm = Place.HandIKTargetWorldCm;
			Slot.GridCell = WorldToGridCell(Slot.EntryStandWorldCm);
			SpatialGrid.FindOrAdd(Slot.GridCell).Add(SlotId);
		}
	}
	return Slot.Room != ERoom::Blocked;
}

bool FSpaceSmartObjectRegistry::ClaimSlotById(
	const int32 SlotId,
	const int32 ClaimantId,
	FSpaceSmartObjectClaim& OutClaim,
	const bool bForPlayer)
{
	OutClaim = FSpaceSmartObjectClaim();
	if (ClaimantId == INDEX_NONE || !LiveSlots.IsValidIndex(SlotId))
	{
		return false;
	}

	FLiveSlot& TargetSlot = LiveSlots[SlotId];
	if (!TargetSlot.bOccupied || TargetSlot.ClaimantId != INDEX_NONE)
	{
		return false;
	}

	const FSpacePropInteractionDef* TargetPropDef = ResolveLivePropDef(TargetSlot);
	if (TargetPropDef == nullptr || !TargetPropDef->Slots.IsValidIndex(TargetSlot.SlotDefIndex))
	{
		return false;
	}
	const FSpaceSmartObjectSlotDef& SlotDef = TargetPropDef->Slots[TargetSlot.SlotDefIndex];
	if (bForPlayer ? (TargetSlot.bNpcOnly || !SlotDef.bAllowPlayer) : (TargetSlot.bPlayerOnly || !SlotDef.bAllowNpc))
	{
		return false;
	}

	if (!bForPlayer && !HasRoom(SlotId)) { return false; }

	const int32 NewHandle = NextClaimHandle++;
	if (NextClaimHandle <= 0)
	{
		NextClaimHandle = 1;
	}

	TargetSlot.ClaimantId = ClaimantId;
	TargetSlot.ClaimHandle = NewHandle;
	ClaimHandleToSlotIndex.Add(NewHandle, SlotId);
	++ActiveClaimCounter;

	PopulateClaimPayload(SlotId, OutClaim);
	return true;
}

bool FSpaceSmartObjectRegistry::ClaimBestTacticalCover(
	const FVector& NpcWorldCm,
	const FVector& ThreatWorldCm,
	const float MaxRadiusM,
	const int32 ClaimantId,
	FSpaceSmartObjectClaim& OutClaim,
	FVector& OutPeekWorldCm,
	uint8& OutPeekMode,
	const bool bForPlayer,
	const uint32 CoverKindMask)
{
	OutClaim = FSpaceSmartObjectClaim();
	OutPeekWorldCm = FVector::ZeroVector;
	OutPeekMode = 0u;

	const uint32 EffectiveMask = CoverKindMask & ESpaceSmartSlotKind::CoverAny;
	if (MaxRadiusM <= 0.0f || EffectiveMask == ESpaceSmartSlotKind::None || ClaimantId == INDEX_NONE)
	{
		return false;
	}

	const double MaxRadiusCm = static_cast<double>(MaxRadiusM) * 100.0;
	const double MaxRadiusCmSq = MaxRadiusCm * MaxRadiusCm;

	const FIntPoint MinCell = WorldToGridCell(NpcWorldCm - FVector(MaxRadiusCm, MaxRadiusCm, 0.0));
	const FIntPoint MaxCell = WorldToGridCell(NpcWorldCm + FVector(MaxRadiusCm, MaxRadiusCm, 0.0));

	int32 BestSlotId = INDEX_NONE;
	double BestScore = 0.0;

	for (int32 CellX = MinCell.X; CellX <= MaxCell.X; ++CellX)
	{
		for (int32 CellY = MinCell.Y; CellY <= MaxCell.Y; ++CellY)
		{
			const TArray<int32>* BucketPtr = SpatialGrid.Find(FIntPoint(CellX, CellY));
			if (BucketPtr == nullptr)
			{
				continue;
			}

			for (const int32 CandidateSlotId : *BucketPtr)
			{
				if (!LiveSlots.IsValidIndex(CandidateSlotId))
				{
					continue;
				}
				const FLiveSlot& Candidate = LiveSlots[CandidateSlotId];
				if (!Candidate.bOccupied || Candidate.ClaimantId != INDEX_NONE)
				{
					continue;
				}
				if ((Candidate.SlotKindMask & EffectiveMask) == 0u)
				{
					continue;
				}

				const FSpacePropInteractionDef* CandidatePropDef = ResolveLivePropDef(Candidate);
				if (CandidatePropDef == nullptr || !CandidatePropDef->Slots.IsValidIndex(Candidate.SlotDefIndex))
				{
					continue;
				}
				const FSpaceSmartObjectSlotDef& CandidateDef = CandidatePropDef->Slots[Candidate.SlotDefIndex];
				if (bForPlayer ? (Candidate.bNpcOnly || !CandidateDef.bAllowPlayer) : (Candidate.bPlayerOnly || !CandidateDef.bAllowNpc))
				{
					continue;
				}

				const double DistSq = FVector::DistSquared(NpcWorldCm, Candidate.EntryStandWorldCm);
				if (DistSq > MaxRadiusCmSq)
				{
					continue;
				}

				FVector ThreatDir = ThreatWorldCm - Candidate.EntryStandWorldCm;
				ThreatDir.Z = 0.0;
				if (!ThreatDir.Normalize())
				{
					continue;
				}

				FVector CoverForward = Candidate.FacingWorld;
				CoverForward.Z = 0.0;
				if (!CoverForward.Normalize())
				{
					continue;
				}

				const double ThreatDot = FVector::DotProduct(CoverForward, ThreatDir);
				if (ThreatDot <= 0.35)
				{
					continue;
				}

				const double DistM = FMath::Sqrt(DistSq) * 0.01;
				const double CandidateScore = (ThreatDot * 100.0) - (DistM * 5.0);
				if (BestSlotId == INDEX_NONE
					|| CandidateScore > BestScore
					|| (CandidateScore == BestScore && CandidateSlotId < BestSlotId))
				{
					BestScore = CandidateScore;
					BestSlotId = CandidateSlotId;
				}
			}
		}
	}

	if (BestSlotId == INDEX_NONE || !ClaimSlotById(BestSlotId, ClaimantId, OutClaim, bForPlayer))
	{
		return false;
	}

	// Select optimal peek target: PopUp (1) for low cover; nearest corner LeanLeft (2) / LeanRight (3) for high cover.
	if (OutClaim.bAllowPopupFire)
	{
		OutPeekMode = 1u;
		OutPeekWorldCm = OutClaim.PopupPeekWorldCm;
	}
	else if (OutClaim.bAllowLeftPeek && OutClaim.bAllowRightPeek)
	{
		const double LeftDistSq = FVector::DistSquared(OutClaim.EntryStandWorldCm, OutClaim.LeftPeekWorldCm);
		const double RightDistSq = FVector::DistSquared(OutClaim.EntryStandWorldCm, OutClaim.RightPeekWorldCm);
		if (LeftDistSq < RightDistSq)
		{
			OutPeekMode = 2u;
			OutPeekWorldCm = OutClaim.LeftPeekWorldCm;
		}
		else
		{
			OutPeekMode = 3u;
			OutPeekWorldCm = OutClaim.RightPeekWorldCm;
		}
	}
	else if (OutClaim.bAllowLeftPeek)
	{
		OutPeekMode = 2u;
		OutPeekWorldCm = OutClaim.LeftPeekWorldCm;
	}
	else if (OutClaim.bAllowRightPeek)
	{
		OutPeekMode = 3u;
		OutPeekWorldCm = OutClaim.RightPeekWorldCm;
	}
	else
	{
		OutPeekMode = 0u;
		OutPeekWorldCm = OutClaim.EntryStandWorldCm;
	}

	return true;
}

bool FSpaceSmartObjectRegistry::ReleaseClaim(const int32 ClaimHandle, const int32 ClaimantId)
{
	if (ClaimHandle == INDEX_NONE || ClaimantId == INDEX_NONE)
	{
		return false;
	}

	const int32* SlotIdxPtr = ClaimHandleToSlotIndex.Find(ClaimHandle);
	if (SlotIdxPtr == nullptr || !LiveSlots.IsValidIndex(*SlotIdxPtr))
	{
		return false;
	}

	FLiveSlot& TargetSlot = LiveSlots[*SlotIdxPtr];
	if (!TargetSlot.bOccupied || TargetSlot.ClaimHandle != ClaimHandle || TargetSlot.ClaimantId != ClaimantId)
	{
		return false;
	}

	TargetSlot.ClaimantId = INDEX_NONE;
	TargetSlot.ClaimHandle = INDEX_NONE;
	ClaimHandleToSlotIndex.Remove(ClaimHandle);
	ActiveClaimCounter = FMath::Max(0, ActiveClaimCounter - 1);
	return true;
}

bool FSpaceSmartObjectRegistry::IsSlotClaimed(int32 SlotId) const
{
	return LiveSlots.IsValidIndex(SlotId) && LiveSlots[SlotId].bOccupied && LiveSlots[SlotId].ClaimHandle!=INDEX_NONE;
}

bool FSpaceSmartObjectRegistry::HoldsSlot(int32 SlotId,int32 ClaimHandle,int32 ClaimantId) const
{
	if (ClaimHandle==INDEX_NONE || ClaimantId==INDEX_NONE || !LiveSlots.IsValidIndex(SlotId)) { return false; }
	const auto& Slot=LiveSlots[SlotId];
	return Slot.bOccupied && Slot.ClaimHandle==ClaimHandle && Slot.ClaimantId==ClaimantId;
}

bool FSpaceSmartObjectRegistry::GetSlotInfo(const int32 SlotId, FSpaceSmartObjectClaim& OutInfo) const
{
	OutInfo = FSpaceSmartObjectClaim();
	if (!LiveSlots.IsValidIndex(SlotId) || !LiveSlots[SlotId].bOccupied)
	{
		return false;
	}
	PopulateClaimPayload(SlotId, OutInfo);
	return true;
}

void FSpaceSmartObjectRegistry::GetBuildingSlotIds(
	const FName SiteKey,
	const int32 BuildingId,
	TArray<int32>& OutSlotIds) const
{
	OutSlotIds.Reset();
	const TArray<int32>* Found = BuildingToSlots.Find(FBuildingKey{SiteKey, BuildingId});
	if (!Found || Found->IsEmpty())
	{
		return;
	}
	OutSlotIds.Reserve(Found->Num());
	for (const int32 SlotIdx : *Found)
	{
		if (LiveSlots.IsValidIndex(SlotIdx) && LiveSlots[SlotIdx].bOccupied && !LiveSlots[SlotIdx].bIsCoverSlot)
		{
			OutSlotIds.Add(SlotIdx);
		}
	}
}
