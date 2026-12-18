#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceSmartObjectRegistry.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceSaffronCounterTest, "SpaceGame.NPC.SaffronCounter",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceSaffronCounterTest::RunTest(const FString& Parameters)
{
	(void)Parameters;
	FSpaceSmartObjectRegistry Registry;
	FString Error;
	if (!Registry.LoadFromFile(FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath(), &Error))
	{
		AddError(Error);
		return false;
	}
	const FName Site(TEXT("saffron_fixture"));
	const FString Bar = TEXT("mkhs_upscale_cocktail_bar_4m");
	const FTransform Frame(FRotator(35., -119., -28.), FVector(227., 431., 166.));
	for (const bool bShelf : {true,false})
	{
		auto Register = [&](const TCHAR* Name)
		{
			return Registry.RegisterSitePropSlot(Site, 18, Bar, Name, Frame, true);
		};
		TestEqual(TEXT("Unknown position is inert"), Register(TEXT("stool_missing")), 0);
		TestEqual(TEXT("One producer"), Register(TEXT("bartender_station")), 1);
		if (!bShelf)
		{
			TestEqual(TEXT("Left stool"), Register(TEXT("bar_stool_0")), 1);
			TestEqual(TEXT("Right stool"), Register(TEXT("bar_stool_2")), 1);
		}
		TestEqual(TEXT("Only installed furniture is usable"), Registry.LiveSlotCount(), bShelf ? 1 : 3);
		FSpaceSmartObjectClaim Claim;
		const FVector Staff = Frame.TransformPosition(FVector(0.,-35.,0.));
		const FVector Top = Frame.TransformPosition(FVector(0.,14.,108.));
		TestTrue(TEXT("Can tend the worktop"), Registry.ClaimNearestSlot(
			Staff,.48f,ESpaceSmartSlotKind::StandVendorCounter,15,Claim));
		TestTrue(TEXT("Counter shares the service origin"), Claim.bHasHandIK && Claim.HandIKTargetWorldCm.Equals(Top,.01));
		TestTrue(TEXT("No absent partners"), Claim.PartnerSlotIds.IsEmpty());
		FSpaceSmartObjectClaim Other;
		TestFalse(TEXT("No duplicate server"), Registry.ClaimNearestSlot(
			Staff,.48f,ESpaceSmartSlotKind::StandVendorCounter,16,Other));
		const FVector Middle = Frame.TransformPosition(FVector(0.,180.,0.));
		TestFalse(TEXT("Middle is free for pickup"), Registry.ClaimNearestSlot(
			Middle,.35f,ESpaceSmartSlotKind::SitAny,16,Other,true));
		TestEqual(TEXT("Seats on either side only"), Registry.ClaimNearestSlot(
			Middle,1.42f,ESpaceSmartSlotKind::SitAny,16,Other,true), !bShelf);
		if (!bShelf) { TestTrue(TEXT("End stool"), Other.SlotName != TEXT("bar_stool_1")); }
		TestEqual(TEXT("All furniture removed"), Registry.UnregisterSite(Site), bShelf ? 1 : 3);
		TestEqual(TEXT("No retained customers"), Registry.ActiveClaimCount(), 0);
	}
	TestEqual(TEXT("Legacy three stool counters still complete"), Registry.RegisterSitePropInstance(
		Site,18,Bar,Frame,true),4);
	Registry.UnregisterBuilding(Site,18);
	TestEqual(TEXT("All slots released"), Registry.LiveSlotCount(),0);
	return true;
}

#endif
