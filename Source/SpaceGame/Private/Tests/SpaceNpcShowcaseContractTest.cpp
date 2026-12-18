// Automation contract test for Phase B Vertical Slice 1 Living NPC Showcase (Track B4-Showcase):
//   - Exact 8-shot manifest (`npc_living_live_1.png` .. `npc_living_live_8.png`) and descriptive labels
//   - Zero legacy override invariants (`SitAstrideSmartObjectCalls == 0`, `StraightenSpineMetaHumanCalls == 0`)
//   - Hard MetaHuman LOD ring caps (`<= 16` Near Face LOD, `<= 48` Mid LOD, `<= 200` Far LOD) & `<= 5.0 ms` Anim CPU budget
//   - Round-trip JSON telemetry serialization (`spacegame_npc_living_showcase_telemetry_v1`)
#if WITH_DEV_AUTOMATION_TESTS

#include "Dom/JsonObject.h"
#include "Misc/AutomationTest.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceAnimInstance.h"

namespace SpaceNpcLivingShowcaseDetail
{
#ifndef SPACE_NPC_LIVING_SHOWCASE_TELEMETRY_DEFINED
#define SPACE_NPC_LIVING_SHOWCASE_TELEMETRY_DEFINED
	struct FTelemetry
	{
		int32 ShotsCaptured = 0;
		int32 ExpectedShots = 8;
		int32 RegisteredSmartObjectSlots = 0;
		int32 ActiveConversationGroups = 0;
		int32 SitAstrideSmartObjectCalls = 0;
		int32 StraightenSpineMetaHumanCalls = 0;
		int32 DoubleClaims = 0;
		int32 NearFaceLodCount = 0;
		int32 MidLodCount = 0;
		int32 FarLodCount = 0;
		double AnimCpuMs = 0.0;
		int32 Failures = 0;
		TArray<FString> ShotFiles;
		TArray<FString> ShotLabels;
	};
#endif

	int32 ShotCount();
	const TCHAR* ShotFileName(int32 Index);
	const TCHAR* ShotLabel(int32 Index);
	bool ValidateTelemetry(const FTelemetry& T, TArray<FString>& OutErrors);
	FString BuildTelemetryJson(const FTelemetry& T);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceNpcShowcaseContractTest, "SpaceGame.NPC.LivingShowcaseContract",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceNpcShowcaseContractTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Canonical 8-Shot Catalog & Label Coverage
	// -------------------------------------------------------------------------
	const int32 TotalShots = SpaceNpcLivingShowcaseDetail::ShotCount();
	TestEqual(TEXT("Phase B Living NPC showcase exposes exactly 8 shots"), TotalShots, 8);

	TSet<FString> SeenFiles;
	TSet<FString> SeenLabels;
	SpaceNpcLivingShowcaseDetail::FTelemetry Nominal;
	Nominal.ExpectedShots = TotalShots;
	Nominal.ShotsCaptured = TotalShots;
	Nominal.RegisteredSmartObjectSlots = 33981;
	Nominal.ActiveConversationGroups = 14;
	Nominal.SitAstrideSmartObjectCalls = 0;
	Nominal.StraightenSpineMetaHumanCalls = 0;
	Nominal.DoubleClaims = 0;
	Nominal.NearFaceLodCount = 12;
	Nominal.MidLodCount = 34;
	Nominal.FarLodCount = 120;
	Nominal.AnimCpuMs = 0.85;
	Nominal.Failures = 0;

	FString CombinedLabels;
	for (int32 Idx = 0; Idx < TotalShots; ++Idx)
	{
		const FString FileStr(SpaceNpcLivingShowcaseDetail::ShotFileName(Idx));
		const FString LabelStr(SpaceNpcLivingShowcaseDetail::ShotLabel(Idx));
		const FString ExpectedFile = FString::Printf(TEXT("npc_living_live_%d.png"), Idx + 1);

		TestEqual(FString::Printf(TEXT("Shot[%d] filename matches npc_living_live_%d.png"), Idx, Idx + 1), FileStr, ExpectedFile);
		TestFalse(FString::Printf(TEXT("Shot[%d] label non-empty"), Idx), LabelStr.IsEmpty());
		TestFalse(FString::Printf(TEXT("Shot[%d] filename unique"), Idx), SeenFiles.Contains(FileStr));
		TestFalse(FString::Printf(TEXT("Shot[%d] label unique"), Idx), SeenLabels.Contains(LabelStr));

		SeenFiles.Add(FileStr);
		SeenLabels.Add(LabelStr);
		Nominal.ShotFiles.Add(FileStr);
		Nominal.ShotLabels.Add(LabelStr);
		CombinedLabels += LabelStr + TEXT(" | ");
	}

	TestEqual(TEXT("Out-of-bounds ShotFileName(-1) returns empty"), FString(SpaceNpcLivingShowcaseDetail::ShotFileName(-1)), FString());
	TestEqual(TEXT("Out-of-bounds ShotFileName(8) returns empty"), FString(SpaceNpcLivingShowcaseDetail::ShotFileName(8)), FString());
	TestEqual(TEXT("Out-of-bounds ShotLabel(8) returns empty"), FString(SpaceNpcLivingShowcaseDetail::ShotLabel(8)), FString());

	// Confirm all 8 required Phase B Vertical Slice 1 scenarios are represented in shot labels.
	TestTrue(TEXT("Labels cover Port Meridian Civic Plaza Cheerful vs Neutral"), CombinedLabels.Contains(TEXT("Cheerful")) && CombinedLabels.Contains(TEXT("Neutral")));
	TestTrue(TEXT("Labels cover Catwalk Planet-Up FBIK Foot-Lock"), CombinedLabels.Contains(TEXT("Catwalk")) && CombinedLabels.Contains(TEXT("FBIK")));
	TestTrue(TEXT("Labels cover Diner sit_diner_booth & sit_bar_stool_high"), CombinedLabels.Contains(TEXT("sit_diner_booth")) && CombinedLabels.Contains(TEXT("sit_bar_stool_high")));
	TestTrue(TEXT("Labels cover Intercom stand_button_press"), CombinedLabels.Contains(TEXT("stand_button_press")));
	TestTrue(TEXT("Labels cover Cargo Haul stand_crate_pickup_drop"), CombinedLabels.Contains(TEXT("stand_crate_pickup_drop")));
	TestTrue(TEXT("Labels cover Mos Karran sit_floor_cushion Defensive vs Angry"), CombinedLabels.Contains(TEXT("sit_floor_cushion")) && CombinedLabels.Contains(TEXT("Defensive")) && CombinedLabels.Contains(TEXT("Angry")));
	TestTrue(TEXT("Labels cover Outpost stand_workbench_repair"), CombinedLabels.Contains(TEXT("stand_workbench_repair")));
	TestTrue(TEXT("Labels cover Wyvern V7 sit_pilot_helm & sit_engineering_chair"), CombinedLabels.Contains(TEXT("sit_pilot_helm")) && CombinedLabels.Contains(TEXT("sit_engineering_chair")));

	// -------------------------------------------------------------------------
	// 2. Nominal Telemetry Validation & Round-Trip JSON Serialization
	// -------------------------------------------------------------------------
	TArray<FString> Errors;
	TestTrue(TEXT("Nominal Phase B showcase telemetry passes validation"),
		SpaceNpcLivingShowcaseDetail::ValidateTelemetry(Nominal, Errors));
	TestEqual(TEXT("Nominal telemetry produces zero errors"), Errors.Num(), 0);

	const FString SerializedJson = SpaceNpcLivingShowcaseDetail::BuildTelemetryJson(Nominal);
	TestFalse(TEXT("Serialized telemetry JSON is non-empty"), SerializedJson.IsEmpty());

	TSharedPtr<FJsonObject> ParsedRoot;
	TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(SerializedJson);
	TestTrue(TEXT("Telemetry JSON parses cleanly via FJsonSerializer"), FJsonSerializer::Deserialize(Reader, ParsedRoot) && ParsedRoot.IsValid());
	if (ParsedRoot.IsValid())
	{
		FString SchemaStr;
		bool bPassedField = false;
		double ShotsCapturedNum = -1.0;
		double SitAstrideNum = -1.0;
		double StraightenSpineNum = -1.0;
		double DoubleClaimsNum = -1.0;
		double NearLodNum = -1.0;
		double MidLodNum = -1.0;
		double RegSlotsNum = -1.0;

		TestTrue(TEXT("JSON contains schema"), ParsedRoot->TryGetStringField(TEXT("schema"), SchemaStr));
		TestEqual(TEXT("Schema matches spacegame_npc_living_showcase_telemetry_v1"), SchemaStr, FString(TEXT("spacegame_npc_living_showcase_telemetry_v1")));
		TestTrue(TEXT("JSON contains passed=true"), ParsedRoot->TryGetBoolField(TEXT("passed"), bPassedField) && bPassedField);
		TestTrue(TEXT("JSON shots_captured == 8"), ParsedRoot->TryGetNumberField(TEXT("shots_captured"), ShotsCapturedNum) && FMath::IsNearlyEqual(ShotsCapturedNum, 8.0));
		TestTrue(TEXT("JSON sit_astride_smart_object_calls == 0"), ParsedRoot->TryGetNumberField(TEXT("sit_astride_smart_object_calls"), SitAstrideNum) && FMath::IsNearlyEqual(SitAstrideNum, 0.0));
		TestTrue(TEXT("JSON straighten_spine_metahuman_calls == 0"), ParsedRoot->TryGetNumberField(TEXT("straighten_spine_metahuman_calls"), StraightenSpineNum) && FMath::IsNearlyEqual(StraightenSpineNum, 0.0));
		TestTrue(TEXT("JSON double_claims == 0"), ParsedRoot->TryGetNumberField(TEXT("double_claims"), DoubleClaimsNum) && FMath::IsNearlyEqual(DoubleClaimsNum, 0.0));
		TestTrue(TEXT("JSON near_face_lod_count == 12"), ParsedRoot->TryGetNumberField(TEXT("near_face_lod_count"), NearLodNum) && FMath::IsNearlyEqual(NearLodNum, 12.0));
		TestTrue(TEXT("JSON mid_lod_count == 34"), ParsedRoot->TryGetNumberField(TEXT("mid_lod_count"), MidLodNum) && FMath::IsNearlyEqual(MidLodNum, 34.0));
		TestTrue(TEXT("JSON registered_smart_object_slots == 33981"), ParsedRoot->TryGetNumberField(TEXT("registered_smart_object_slots"), RegSlotsNum) && FMath::IsNearlyEqual(RegSlotsNum, 33981.0));

		const TArray<TSharedPtr<FJsonValue>>* ShotsArr = nullptr;
		TestTrue(TEXT("JSON shots array has 8 entries"), ParsedRoot->TryGetArrayField(TEXT("shots"), ShotsArr) && ShotsArr && ShotsArr->Num() == 8);

		const TSharedPtr<FJsonObject>* CapsObj = nullptr;
		TestTrue(TEXT("JSON contains caps object"), ParsedRoot->TryGetObjectField(TEXT("caps"), CapsObj) && CapsObj && CapsObj->IsValid());
		if (CapsObj && CapsObj->IsValid())
		{
			double NearCap = 0.0;
			double MidCap = 0.0;
			TestTrue(TEXT("caps.near_face_lod_max == 16"), (*CapsObj)->TryGetNumberField(TEXT("near_face_lod_max"), NearCap) && FMath::IsNearlyEqual(NearCap, 16.0));
			TestTrue(TEXT("caps.mid_lod_max == 48"), (*CapsObj)->TryGetNumberField(TEXT("mid_lod_max"), MidCap) && FMath::IsNearlyEqual(MidCap, 48.0));
		}
	}

	// -------------------------------------------------------------------------
	// 3. Negative Gate Invariants: Legacy Overrides, Double Claims & LOD Caps
	// -------------------------------------------------------------------------
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry BadSit = Nominal;
		BadSit.SitAstrideSmartObjectCalls = 1;
		TestFalse(TEXT("SitAstrideSmartObjectCalls > 0 is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(BadSit, Errors));
		const FString BadSitJson = SpaceNpcLivingShowcaseDetail::BuildTelemetryJson(BadSit);
		TSharedPtr<FJsonObject> BadSitObj;
		TSharedRef<TJsonReader<>> BadSitReader = TJsonReaderFactory<>::Create(BadSitJson);
		bool bBadPassed = true;
		const TArray<TSharedPtr<FJsonValue>>* BadErrs = nullptr;
		TestTrue(TEXT("BadSit JSON parses cleanly"), FJsonSerializer::Deserialize(BadSitReader, BadSitObj) && BadSitObj.IsValid());
		if (BadSitObj.IsValid())
		{
			TestTrue(TEXT("BadSit JSON marks passed=false"), BadSitObj->TryGetBoolField(TEXT("passed"), bBadPassed) && !bBadPassed);
			TestTrue(TEXT("BadSit JSON records >= 1 validation error"), BadSitObj->TryGetArrayField(TEXT("errors"), BadErrs) && BadErrs && BadErrs->Num() >= 1);
		}
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry BadSpine = Nominal;
		BadSpine.StraightenSpineMetaHumanCalls = 1;
		TestFalse(TEXT("StraightenSpineMetaHumanCalls > 0 is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(BadSpine, Errors));
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry BadClaim = Nominal;
		BadClaim.DoubleClaims = 1;
		TestFalse(TEXT("DoubleClaims > 0 is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(BadClaim, Errors));
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry BoundaryPass = Nominal;
		BoundaryPass.NearFaceLodCount = 16;
		BoundaryPass.MidLodCount = 48;
		BoundaryPass.FarLodCount = 200;
		BoundaryPass.AnimCpuMs = 5.0;
		TestTrue(TEXT("Exact cap boundaries (16/48/200, 5.0 ms) pass cleanly"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(BoundaryPass, Errors));
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry OverNear = Nominal;
		OverNear.NearFaceLodCount = 17;
		TestFalse(TEXT("NearFaceLodCount == 17 (> 16) is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(OverNear, Errors));
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry OverMid = Nominal;
		OverMid.MidLodCount = 49;
		TestFalse(TEXT("MidLodCount == 49 (> 48) is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(OverMid, Errors));
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry OverCpu = Nominal;
		OverCpu.AnimCpuMs = 5.25;
		TestFalse(TEXT("AnimCpuMs == 5.25 (> 5.0 ms) is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(OverCpu, Errors));
	}
	{
		SpaceNpcLivingShowcaseDetail::FTelemetry ShortShots = Nominal;
		ShortShots.ShotsCaptured = 7;
		TestFalse(TEXT("ShotsCaptured == 7 (!= 8) is rejected"), SpaceNpcLivingShowcaseDetail::ValidateTelemetry(ShortShots, Errors));
	}

	// -------------------------------------------------------------------------
	// 4. USpaceAnimInstance Legacy Retirement Guard & Pipeline Counter Reset
	// -------------------------------------------------------------------------
	TestFalse(TEXT("MetaHuman pipeline disables StraightenSpine unless sealed EVA opt-in"),
		USpaceAnimInstance::ShouldApplyStraightenSpine(true, false));
	TestFalse(TEXT("Smart-Object slot disables legacy SitAstride"),
		USpaceAnimInstance::ShouldApplySitAstride(true, true));
	USpaceAnimInstance::ResetPipelineTelemetryCounters();
	TestEqual(TEXT("ResetPipelineTelemetryCounters zeroes StraightenSpine count"),
		USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount(), 0);
	TestEqual(TEXT("ResetPipelineTelemetryCounters zeroes SitAstride count"),
		USpaceAnimInstance::GetSitAstrideSmartObjectCallCount(), 0);

	return !HasAnyErrors();
}

#endif // WITH_DEV_AUTOMATION_TESTS
