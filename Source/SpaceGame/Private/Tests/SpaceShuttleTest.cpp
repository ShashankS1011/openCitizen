#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceShuttleStorage.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShuttleTest, "SpaceGame.StarlingPost.FlightCover",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShuttleTest::RunTest(const FString& Parameters)
{
	using namespace Starling;
	(void)Parameters;

	const TSharedRef<FJsonObject> Root=MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("ship"),TEXT("wyvern"));
	Root->SetNumberField(TEXT("credits"),1288);
	TestEqual(TEXT("Pre-service saves have no letter"),Storage::Read(Root),0);

	Cover Original,Arrived;
	for (int32 Start : {0,1})
	{
		Original.Restore(0);
		const int32 End=1-Start;
		auto SaveAndRecover=[&]()
		{
			Storage::Write(Root,Original.Code());
			FString Data;
			TSharedPtr<FJsonObject> Loaded;
			if (!TestTrue(TEXT("Store"),FJsonSerializer::Serialize(Root,TJsonWriterFactory<>::Create(&Data)))
				|| !TestTrue(TEXT("Reload"),FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Data),Loaded)))
			{
				return false;
			}
			// Save again while the optional route is absent.
			const int32 Kept=Storage::Read(Loaded);
			Storage::Write(Root,Kept);
			const auto Was=Arrived.Revision;
			Arrived.Restore(Storage::Read(Root));
			TestEqual(TEXT("No shipment changed"),Arrived.Code(),Original.Code());
			TestEqual(TEXT("No ticket charge"),Root->GetNumberField(TEXT("credits")),1288.);
			TestEqual(TEXT("No ship change"),Root->GetStringField(TEXT("ship")),FString(TEXT("wyvern")));
			TestTrue(TEXT("Reset invalidates old menu"),Was!=Arrived.Revision);
			for (int32 I : {0,1})
			{
				TestTrue(TEXT("Same owner"),Arrived.At(I)==Original.At(I));
				for (int32 Ink : {0,1})
				{
					TestTrue(TEXT("Visible marks survive"),Arrived.Marked(I,Ink)==Original.Marked(I,Ink));
				}
			}
			return true;
		};
		TestTrue(TEXT("Issued at counter"),Original.Exchange(Start,EAction::Accept,Original.Revision));
		if (!SaveAndRecover()) { return false; }
		TestFalse(TEXT("A desk visit cannot replace a crossing"),Arrived.Exchange(End,EAction::Deliver,Arrived.Revision));
		Original.Land(End);
		if (!SaveAndRecover()) { return false; }
		TestTrue(TEXT("Delivered"),Original.Exchange(End,EAction::Deliver,Original.Revision));
		if (!SaveAndRecover()) { return false; }
		Original.Land(Start);
		if (!SaveAndRecover()) { return false; }
		TestTrue(TEXT("Framed"),Original.Exchange(Start,EAction::Present,Original.Revision));
		if (!SaveAndRecover()) { return false; }
		TestTrue(TEXT("Both stamps"),Arrived.Done());
		Storage::Write(Root,0);
		TestFalse(TEXT("Cleared old copy"),Root->HasField(Storage::Field));
	}
	Root->SetStringField(Storage::Field,TEXT("9"));
	TestEqual(TEXT("Disallow string masquerading as a stamp"),Storage::Read(Root),0);
	Root->SetNumberField(Storage::Field,8.999);
	TestEqual(TEXT("No fractional postmarks"),Storage::Read(Root),0);
	Root->SetNumberField(Storage::Field,11);
	TestEqual(TEXT("Unknown version"),Storage::Read(Root),0);
	return true;
}
#endif
