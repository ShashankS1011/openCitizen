#if WITH_DEV_AUTOMATION_TESTS

#include "SpaceMeridianDistricts.h"
#include "SpaceMeridianWear.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/AutomationTest.h"
#include "Misc/PackageName.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceMeridianWearTest, "SpaceGame.Meridian.WardMaterials",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSpaceMeridianWearTest::RunTest(const FString& Parameters)
{
	(void)Parameters;
	using namespace SpaceMeridianWear;
	using FRow = FCollection::FRow;

	const FString Shop = TEXT("/Game/Art/Modular/NightLane/SM_nl41_splice.SM_nl41_splice");
	const FString Paving = TEXT("/Game/Art/Modular/MeridianPaving/SM_mp45_012.SM_mp45_012");
	const FRow Paths = { MakeShared<FJsonValueString>(Shop), MakeShared<FJsonValueString>(Paving),
		MakeShared<FJsonValueString>(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_lot1_body.SM_ub49_lot1_body")),
		MakeShared<FJsonValueString>(TEXT("/Game/Art/Modular/NightLane/SM_nl41_word_dye_1.SM_nl41_word_dye_1")) };
	const FString Plan = TEXT("{\"wards\":[")
		TEXT("[1,0.95,0.05,0.1,1,1,0.3,1,1,1,1,1,1,-90,-10,-70,-10,-70,10,-90,10],")
		TEXT("[2,0.60,0.47,0.1,1,1,0.3,1,1,1,1,1,1,-10,-10,10,-10,10,10,-10,10],")
		TEXT("[3,0.10,0.93,0.8,1,1,0.3,1,1,1,1,1,1,70,-10,90,-10,90,10,70,10]],")
		TEXT("\"paving_profiles\":[[\"") + Paving + TEXT("\",3]]}");
	TSharedPtr<FJsonObject> Doc;
	FSpaceMeridianDistricts Wards;
	if (!TestTrue(TEXT("Three surveyed lots"), FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Plan), Doc)
		&& Wards.Build(Doc))) { return false; }
	auto Row = [](double X)
	{
		FRow Values;
		for (double Value : { 0., 0., X, 0., 1., 0. }) { Values.Add(MakeShared<FJsonValueNumber>(Value)); }
		return Values;
	};
	FCollection Palette;
	TestEqual(TEXT("Prior mode keeps the original kind"), Palette.Group(3, 0, Row(-80.)).Key, 3);
	Palette.Prepare(Paths, 5, Wards);
	const auto Clean = Palette.Group(3, 0, Row(-80.));
	const auto Mid = Palette.Group(3, 0, Row(0.));
	const auto Worn = Palette.Group(3, 0, Row(80.));
	TestTrue(TEXT("Retail conditions"), Clean.State == ECondition::Maintained
		&& Mid.State == ECondition::Working && Worn.State == ECondition::Weathered);
	TestTrue(TEXT("Split only after all topiary variants"), Clean.Key >= 9000 && Mid.Key != Clean.Key
		&& Worn.Key != Mid.Key && Worn.Key != Clean.Key && Worn.Key % 1000 == 3);
	TestEqual(TEXT("Shared group within a ward"), Palette.Group(3, 0, Row(5.)).Key, Mid.Key);
	TestEqual(TEXT("Unmapped"), Palette.Group(3, 0, Row(250.)).Key, 3);
	TestEqual(TEXT("Building keeps its source group"), Palette.Group(2003, 2, Row(0.)).Key, 2003);
	TestTrue(TEXT("Paving follows its signed address"), Palette.Group(1003, 1, Row(-80.)).State == Worn.State);
	TestTrue(TEXT("Emissive accessory stays native"), Palette.Group(3003, 3, Row(80.)).State == ECondition::Original);

	const FPair Rib = { .94f, .03f }, Stone = { .6f, .3f };
	const auto NewRib = Adjust(Rib, Worn.State), NewStone = Adjust(Stone, Worn.State);
	TestTrue(TEXT("Material identities retained"), NewRib.Wealth > NewStone.Wealth && NewRib.Wear < NewStone.Wear);
	TestTrue(TEXT("Wear increases through the three grades"), Adjust(Rib, Clean.State).Wear < Adjust(Rib, Mid.State).Wear
		&& Adjust(Rib, Mid.State).Wear < NewRib.Wear);

	// Use the installed tenant when available. Local source checkouts without
	// the NightLane pack can still exercise both lookups on a real material.
	UStaticMesh* Mesh = nullptr;
	if (FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Shop)))
	{
		Mesh = LoadObject<UStaticMesh>(nullptr, *Shop);
		if (!TestNotNull(TEXT("Splice shop"), Mesh)) { return false; }
	}
	else
	{
		const FString Path = TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCInt_StructuralRib.MI_PBR_SCInt_StructuralRib");
		if (!FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path)))
		{
			AddInfo(TEXT("Install the PBR material pack to exercise the component lookups."));
			return true;
		}
		UMaterialInterface* Steel = LoadObject<UMaterialInterface>(nullptr, *Path);
		if (!TestNotNull(TEXT("Stock rib"), Steel)) { return false; }
		Mesh = NewObject<UStaticMesh>();
		Mesh->GetStaticMaterials().Emplace(Steel);
	}
	int32 Trim = INDEX_NONE;
	for (int32 I = 0; I < Mesh->GetStaticMaterials().Num(); ++I)
	{
		if (Mesh->GetMaterial(I) && Mesh->GetMaterial(I)->GetFName() == TEXT("MI_PBR_SCInt_StructuralRib")) { Trim = I; }
	}
	if (!TestTrue(TEXT("Steel rib"), Trim != INDEX_NONE)) { return false; }
	const auto* Authored = Mesh->GetMaterial(Trim);
	FPair Before{};
	if (!TestTrue(TEXT("Stock shader parameters"), Authored->GetScalarParameterValue(FName(TEXT("Wealth")), Before.Wealth)
		&& Authored->GetScalarParameterValue(FName(TEXT("Wear")), Before.Wear))) { return false; }
	auto Part = [&](FGroup Group)
	{
		auto* Component = NewObject<UHierarchicalInstancedStaticMeshComponent>();
		Component->SetStaticMesh(Mesh);
		Component->SetNumCustomDataFloats(6);
		Palette.Apply(*Component, Group);
		TestEqual(TEXT("Original custom channels"), Component->NumCustomDataFloats, 6);
		for (int32 I = 0; I < Mesh->GetStaticMaterials().Num(); ++I)
		{
			const auto* Original = Mesh->GetMaterial(I);
			if (Original && Original->GetName().StartsWith(TEXT("MI_NL41_")))
			{
				TestTrue(TEXT("Lamp colour untouched"), Original == Component->GetMaterial(I));
			}
		}
		TestTrue(TEXT("Ordinary and Nanite audit paths agree"),
			Component->GetMaterial(Trim) == Component->GetNaniteAuditMaterial(Trim));
		return Cast<UMaterialInstanceDynamic>(Component->GetMaterial(Trim));
	};
	auto* A = Part(Clean);
	auto* B = Part(Worn);
	if (!TestNotNull(TEXT("Maintained rib"), A) || !TestNotNull(TEXT("Weathered rib"), B)) { return false; }
	TestTrue(TEXT("Reuse only a matching pair"), Part(Worn) == B && A != B);
	TestTrue(TEXT("Actual shader inputs are different"),
		A->K2_GetScalarParameterValue(TEXT("Wear")) < B->K2_GetScalarParameterValue(TEXT("Wear")) &&
		A->K2_GetScalarParameterValue(TEXT("Wealth")) > B->K2_GetScalarParameterValue(TEXT("Wealth")));
	const auto Target = Adjust(Before, Worn.State);
	TestTrue(TEXT("Actual shader inputs include the parent finish"),
		FMath::IsNearlyEqual(B->K2_GetScalarParameterValue(TEXT("Wear")), Target.Wear)
		&& FMath::IsNearlyEqual(B->K2_GetScalarParameterValue(TEXT("Wealth")), Target.Wealth));
	auto* Protected = NewObject<UHierarchicalInstancedStaticMeshComponent>();
	Protected->SetStaticMesh(Mesh);
	Protected->SetMaterial(Trim, A);
	Palette.Apply(*Protected, Worn);
	TestTrue(TEXT("Keep pre-existing component overrides"), Protected->GetMaterial(Trim) == A);
	FPair After{};
	TestTrue(TEXT("The mesh and its source material did not change"), Mesh->GetMaterial(Trim) == Authored
		&& Authored->GetScalarParameterValue(FName(TEXT("Wealth")), After.Wealth)
		&& Authored->GetScalarParameterValue(FName(TEXT("Wear")), After.Wear)
		&& Before.Wealth == After.Wealth && Before.Wear == After.Wear);
	return true;
}

#endif
