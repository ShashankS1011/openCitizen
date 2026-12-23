#include "SpaceQuarterActivity.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceQuarterActivityTest, "SpaceGame.Meridian.VenueIndex",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceQuarterActivityTest::RunTest(const FString&)
{
	using FRows = TArray<TSharedPtr<FJsonValue>>;
	const FString Venue = TEXT(R"VENUE(
		{"walks":[[72,15,48,0,2,48,5,2],[72,14,48,5,2,48,0,9]],
		"activity":{"version":1,"places":[
		 {"id":"cafe","kind":"tea","block":72,"district":"coast","trade":"pier",
		  "wealth":0.3,"seediness":0.85,"day":0.9,"night":0.7,"walk":0,"slots":[
		   {"use":"seat","point":[47.5,0,2],"approach":[48,0,2],"seat_height":0.46,"facing":[1,0,0]},
		   {"use":"seat","point":[48.5,0,2],"approach":[48,0,2],"seat_height":0.46,"facing":[-1,0,0]}]},
		 {"id":"upstairs","kind":"counter","block":72,"district":"coast","trade":"pier",
		  "wealth":0.4,"seediness":0.6,"day":0.1,"night":1,"walk":1,"slots":[
		   {"use":"staff","point":[48,0,9],"approach":[48,1,9],"seat_height":0,"facing":[1,0,0]}]}]}}
	)VENUE");
	TSharedPtr<FJsonObject> Doc;
	const FRows* Walks=nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Venue),Doc) ||
		!Doc->TryGetArrayField(TEXT("walks"),Walks)) { return false; }
	const TArray<FVector> Points={FVector(48.,0.,2.),FVector(48.,5.,2.),FVector(48.,0.,9.)};
	FSpaceQuarterActivity Index;
	if (!TestTrue(TEXT("Read issued venue addresses"),Index.Read(Doc,*Walks,Points))) { return false; }
	TestEqual(TEXT("All slots"),Index.SlotCount(),3);
	const auto* Cafe=Index.Find(TEXT("cafe"));
	const auto* Booth=Index.Find(TEXT("upstairs"));
	if (!Cafe || !Booth) { return false; }
	TestEqual(TEXT("Visit starts at table"),Cafe->MeetingNode,0);
	TestEqual(TEXT("Counter walk ends at booth"),Booth->MeetingNode,2);
	TestEqual(TEXT("Counter is not an aisle to the staff side"),Booth->Slots[0].ApproachNode,INDEX_NONE);
	TArray<int32> Hits;
	Index.Nearby(Points[0],.5,Hits);
	TestTrue(TEXT("Two cells, one place"),Hits.Num()==1 && Hits[0]==0);
	Index.Nearby(Points[2],1.,Hits);
	TestTrue(TEXT("Separate storeys"),Hits.Num()==1 && Hits[0]==1);
	Index.Nearby(Points[2],800.,Hits);
	TestTrue(TEXT("Venue order"),Hits.Num()==2 && Hits[0]==1 && Hits[1]==0);
	TestFalse(TEXT("Missing node"),Index.Read(Doc,*Walks,{}));
	TestEqual(TEXT("Failed load keeps whole previous index"),Index.SlotCount(),3);
	Doc->RemoveField(TEXT("activity"));
	TestTrue(TEXT("Legacy layout"),Index.Read(Doc,*Walks,Points));
	Index.Nearby(Points[2],1.,Hits);
	TestTrue(TEXT("No stale hits after removal"),Hits.IsEmpty() && !Index.Find(TEXT("cafe")));
	return true;
}

#endif
