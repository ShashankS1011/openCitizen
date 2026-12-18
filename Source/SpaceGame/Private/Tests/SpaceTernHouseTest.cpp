#if WITH_DEV_AUTOMATION_TESTS

#include "Dom/JsonObject.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceCityInteriors.h"
#include "SpaceGuestStorage.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceTernHouseTest, "SpaceGame.Meridian.TernHouse",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceTernHouseTest::RunTest(const FString& Parameters)
{
	(void)Parameters;
	constexpr int32 Crown = 50646;
	constexpr int32 Other = 9840;
	struct FTravelFunds
	{
		int32 Balance = 193;
		int32 Credits() const { return Balance; }
		void Pay(int32 Amount) { Balance += Amount; }
		bool Spend(int32 Amount)
		{
			if (Amount>Balance) { return false; }
			Balance -= Amount;
			return true;
		}
	} Funds;

	FSpaceGuestStay Stay;
	SpaceGuestStorage::FLockers Bags;
	TestTrue(TEXT("Book a room"),Stay.Book(Funds,Stay.Revision(),Crown,201)==FSpaceGuestStay::EBooking::Accepted);
	TestTrue(TEXT("Ask about lost property"),Stay.Ask(Stay.Revision(),Crown));
	TestTrue(TEXT("Retrieve case"),Stay.Collect(Stay.Revision(),Crown,201));
	const auto OldKey = Stay.Revision();
	Bags.FindOrAdd(Crown).Add(TEXT("spares"),2);
	Bags.FindOrAdd(Other).Add(TEXT("jacket"),1,.71f);
	Bags.FindOrAdd(8888).Add(TEXT("jacket"),1,.94f);
	Bags[Crown].Credits = 267;
	const TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("ship"),TEXT("Wyvern"));
	SpaceGuestStorage::Write(Stay,Bags,Root);

	FString Bytes;
	TSharedPtr<FJsonObject> Loaded;
	if (!TestTrue(TEXT("Serialize save"),FJsonSerializer::Serialize(Root,TJsonWriterFactory<>::Create(&Bytes))))
	{
		return false;
	}
	if (!TestTrue(TEXT("Restore save"),FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Bytes),Loaded)))
	{
		return false;
	}
	SpaceGuestStorage::Read(Stay,Bags,Loaded);
	TestTrue(TEXT("Read room from save"),Stay.Owns(Crown,201));
	TestTrue(TEXT("Read plate from save"),Stay.Plate()==FSpaceGuestStay::EPlate::Found);
	TestFalse(TEXT("Previous menu expired"),Stay.CheckOut(Funds,OldKey,Crown));
	TestTrue(TEXT("Refund from another branch"),Stay.CheckOut(Funds,Stay.Revision(),Other));
	TestFalse(TEXT("No double refund"),Stay.CheckOut(Funds,Stay.Revision(),Crown));
	TestEqual(TEXT("Deposit paid once"),Funds.Balance,193);
	TestEqual(TEXT("Ignore unknown branch"),Bags.Num(),2);
	if (!Bags.Contains(Crown) || !Bags.Contains(Other) || Bags[Other].Num()!=1) { return false; }
	TestEqual(TEXT("No cash in bags"),Bags[Crown].Credits,0);
	TestEqual(TEXT("Branch capacity from game"),Bags[Crown].CapacityKg,32.);
	TestEqual(TEXT("Count after check-out"),Bags[Crown].Count(TEXT("spares")),2);
	TestEqual(TEXT("Original condition"),Bags[Other].Stacks()[0].Condition,.71f);
	FSpaceInventory Pack;
	Pack.CapacityKg = 1.;
	TestEqual(TEXT("Insufficient room"),FSpaceInventory::Move(Bags[Crown],Pack,0,1),0);
	TestEqual(TEXT("Contents remain in branch"),Bags[Crown].Count(TEXT("spares")),2);
	Pack.CapacityKg = 5.;
	TestEqual(TEXT("Retrieve at desk"),FSpaceInventory::Move(Bags[Crown],Pack,0,2),2);
	TestEqual(TEXT("Cannot retrieve again"),FSpaceInventory::Move(Bags[Crown],Pack,0,1),0);
	SpaceGuestStorage::Write(Stay,Bags,Root);
	TestFalse(TEXT("No old room key"),Root->HasField(TEXT("tern_house")));
	SpaceGuestStorage::Read(Stay,Bags,Root);
	TestFalse(TEXT("No copied bags"),Bags.Contains(Crown));
	TestTrue(TEXT("Uncollected property at another desk"),Bags.Contains(Other));

	// Loading a pre-hotel save after a new one also resets stale state.
	TestTrue(TEXT("Book another room"),Stay.Book(Funds,Stay.Revision(),Crown,302)==FSpaceGuestStay::EBooking::Accepted);
	const auto Harbour = FSpaceGuestStay::EStudy::Harbour;
	TestTrue(TEXT("Recognise the harbour"),Stay.Identify(Stay.Revision(),Crown,Harbour,2)==FSpaceGuestStay::EGuess::Earned);
	TestTrue(TEXT("Return key"),Stay.CheckOut(Funds,Stay.Revision(),Crown));
	SpaceGuestStorage::Write(Stay,Bags,Root);
	SpaceGuestStorage::Read(Stay,Bags,Root);
	TestTrue(TEXT("Stamp travels after check-out"),Stay.StampCount()==1 && Stay.Stamped(Harbour));
	TestTrue(TEXT("No reissued key or refund"),!Stay.Host() && !Stay.Held() && !Stay.CheckOut(Funds,Stay.Revision(),Crown));
	TestTrue(TEXT("Book a new room"),Stay.Book(Funds,Stay.Revision(),Other,201)==FSpaceGuestStay::EBooking::Accepted);
	SpaceGuestStorage::Read(Stay,Bags,MakeShared<FJsonObject>());
	TestTrue(TEXT("Older saves have no outstanding keys"),!Stay.Host() && !Stay.Held() && !Stay.StampCount() && Bags.IsEmpty());

	// Use the same full-shell parser as the live optional layer.
	const FString File = FPaths::ProjectContentDir()/TEXT("Places/meridian_next_tern_house_v1.json");
	FString LayerText, Reason;
	TSharedPtr<FJsonObject> Data;
	if (!TestTrue(TEXT("Load room manifest"),FFileHelper::LoadFileToString(LayerText,*File)
		&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(LayerText),Data))) { return false; }
	FSpaceCityInteriorManifest Manifest;
	if (!TestTrue(TEXT("Parse all guest rooms"),Manifest.LoadFromJsonObject(Data,&Reason))) { AddError(Reason); return false; }
	TestEqual(TEXT("Addresses"),Manifest.Buildings.Num(),17);
	for (const auto& Unit : Manifest.Buildings)
	{
		TestEqual(TEXT("Rooms"),Unit.Rooms.Num(),29);
		TestEqual(TEXT("Doors"),Unit.InteriorDoors.Num(),15);
		TestEqual(TEXT("Furnishing records"),Unit.Props.Num(),17);
		int32 Locked = 0;
		for (const auto& Door : Unit.InteriorDoors)
		{
			TestFalse(TEXT("Physical leaf"),Door.bIsOpenArch);
			TestTrue(TEXT("Matching local and site coordinates"),
				Unit.BuildingLocalToSiteM(Door.LocalPosM).Equals(Door.WorldPosM,.01));
			if (Door.LeafState==TEXT("locked")) { ++Locked; }
		}
		TestEqual(TEXT("All suite entrances start locked"),Locked,4);
	}
	return true;
}
#endif

