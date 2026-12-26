#if WITH_DEV_AUTOMATION_TESTS

#include "../SpacePlaceRoom.h"
#include "Components/BoxComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpacePlaceRoomTest, "SpaceGame.NPC.PlaceRoom",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpacePlaceRoomTest::RunTest(const FString& Parameters)
{
	using namespace SpacePlaceRoom;
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!World) { AddError(TEXT("no world to test in")); return false; }
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	Context.SetCurrentWorld(World);
	AActor* Yard = World->SpawnActor<AActor>();
	TArray<UBoxComponent*> Things;
	// (Low and high corner, so that a wall's face can be read off.)
	const auto Put = [&](const TCHAR* Name, const FVector& Low, const FVector& High)
	{
		UBoxComponent* Box = NewObject<UBoxComponent>(Yard, MakeUniqueObjectName(Yard, UBoxComponent::StaticClass(), FName(Name)));
		Box->SetMobility(EComponentMobility::Movable);
		Box->SetBoxExtent((High-Low)*.5);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetWorldLocation((Low+High)*.5);
		Box->RegisterComponentWithWorld(World);
		Things.Add(Box);
		return Box;
	};
	const auto Clear = [&]() { for (UBoxComponent* Each : Things) { Each->DestroyComponent(); } Things.Reset(); };
	const auto Is = [&](const TCHAR* What, const FSpaceSmartObjectClaim& Place, const EIs Wanted) { TestEqual(What, int32(Test(*World, FVector::UpVector, Place)), int32(Wanted)); };
	const auto Nobody = [](const FVector&) { return false; };

	// A machine whose glass is at x = 0 and looks to -x, its customer 72 cm before it.
	FSpaceSmartObjectClaim Machine;
	Machine.PartId = TEXT("mkl_vending_dispenser_unit");
	Machine.SlotKindMask = ESpaceSmartSlotKind::StandKioskBrowse;
	Machine.EntryStandWorldCm = FVector(-72., 0., 0.); Machine.FacingWorld = FVector::ForwardVector;
	Machine.HandIKTargetWorldCm = FVector(0., 0., 124.); Machine.bHasHandIK = true;
	Is(TEXT("no floor yet: not to be told"), Machine, EIs::NotToBeTold);
	const auto Ground = [&]() { Put(TEXT("floor"), FVector(-600., -600., -20.), FVector(600., 600., 0.)); Put(TEXT("mkl_vending_dispenser_unit"), FVector(0., -45., 0.), FVector(80., 45., 200.)); };
	Ground();
	Is(TEXT("a machine in the open is free"), Machine, EIs::Free);
	Put(TEXT("wall"), FVector(-230., -400., 0.), FVector(-200., 400., 300.));
	Is(TEXT("a machine two metres from a wall is free"), Machine, EIs::Free);
	Clear(); Ground(); Put(TEXT("wall"), FVector(-110., -400., 0.), FVector(-80., 400., 300.));
	Is(TEXT("glass 80 cm from a wall: they would be squeezed in"), Machine, EIs::Blocked);
	Clear(); Ground(); Put(TEXT("wall"), FVector(-48., -400., 0.), FVector(-45., 400., 300.));
	Is(TEXT("glass 45 cm from a thin wall: they would be in the shop behind it"), Machine, EIs::Blocked);
	{
		FSpaceSmartObjectClaim Along = Machine;
		TestFalse(TEXT("and no place along the front helps"), Beside(*World, FVector::UpVector, Along, Nobody));
	}
	Clear(); Ground(); Put(TEXT("wall"), FVector(-500., -400., 0.), FVector(-20., 400., 300.));
	Is(TEXT("glass 20 cm from a thick house"), Machine, EIs::Blocked);
	Clear(); Ground(); UBoxComponent* Pane = Put(TEXT("pane"), FVector(-32., -200., 0.), FVector(-30., 200., 300.));
	Pane->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Is(TEXT("a shop window between them and the machine, though one can see through it"), Machine, EIs::Blocked);
	Clear(); Ground(); UBoxComponent* Passing = Put(TEXT("car"), FVector(-110., -60., 0.), FVector(-50., 60., 180.));
	Passing->SetCollisionObjectType(ECC_WorldDynamic);
	Is(TEXT("what moves has no say"), Machine, EIs::Free);

	// A stall three metres wide with a crate where one customer was to stand.
	Clear();
	Put(TEXT("floor"), FVector(-600., -600., -20.), FVector(600., 600., 0.));
	Put(TEXT("fs_market_stall_4m"), FVector(0., -150., 0.), FVector(60., 150., 96.));
	Put(TEXT("crate"), FVector(-90., -30., 0.), FVector(-30., 20., 110.));
	FSpaceSmartObjectClaim Customer = Machine;
	Customer.PartId = TEXT("fs_market_stall_4m"); Customer.EntryStandWorldCm = FVector(-50., 0., 0.); Customer.HandIKTargetWorldCm = FVector(2., 0., 96.);
	Is(TEXT("a customer in a crate"), Customer, EIs::Blocked);
	FSpaceSmartObjectClaim Along = Customer;
	TestTrue(TEXT("stands beside it"), Beside(*World, FVector::UpVector, Along, Nobody));
	TestTrue(TEXT("free, still before the stall, and as far from it"), Test(*World, FVector::UpVector, Along) == EIs::Free && FMath::Abs(Along.EntryStandWorldCm.Y) < 150. && FMath::IsNearlyEqual(Along.EntryStandWorldCm.X, -50., .1));
	Along = Customer;
	TestFalse(TEXT("but not where somebody has a place already"), Beside(*World, FVector::UpVector, Along, [](const FVector&) { return true; }));
	{
		// A counter with a shelf in it, and a seller's place in the middle of both.
		Clear();
		Put(TEXT("floor"), FVector(-600., -600., -20.), FVector(600., 600., 0.));
		Put(TEXT("shelf"), FVector(-90., -80., 50.), FVector(-20., 80., 57.));
		Put(TEXT("top"), FVector(-90., -80., 92.), FVector(-20., 80., 96.));
		FSpaceSmartObjectClaim Within = Customer;
		Within.SlotKindMask = ESpaceSmartSlotKind::StandVendorCounter; Within.EntryStandWorldCm = FVector(-55., 0., 0.); Within.bHasHandIK = false;
		Is(TEXT("somebody in a counter, its shelf is not the floor"), Within, EIs::Blocked);
	}
	FSpaceSmartObjectClaim Seller = Customer;
	Seller.SlotKindMask = ESpaceSmartSlotKind::StandVendorCounter;
	TestFalse(TEXT("a seller does not move along the front"), Beside(*World, FVector::UpVector, Seller, Nobody));

	// A chair, and the same chair with a wall across it. Its own back and seat do not count.
	Clear();
	Put(TEXT("floor"), FVector(-600., -600., -20.), FVector(600., 600., 0.));
	Put(TEXT("mk_chair_seat"), FVector(-25., -25., 0.), FVector(25., 25., 45.));
	Put(TEXT("mk_chair_back"), FVector(-28., -25., 45.), FVector(-16., 25., 110.));
	FSpaceSmartObjectClaim Chair;
	Chair.PartId = TEXT("mk_chair"); Chair.SlotKindMask = ESpaceSmartSlotKind::SitOfficeChair;
	Chair.EntryStandWorldCm = FVector(70., 0., 0.); Chair.SeatHipWorldCm = FVector(0., 0., 49.); Chair.bHasSeatHip = true; Chair.FacingWorld = FVector::ForwardVector;
	Is(TEXT("a chair is free though it is itself solid"), Chair, EIs::Free);
	Put(TEXT("table"), FVector(28., -60., 70.), FVector(110., 60., 74.));
	Is(TEXT("and at a table"), Chair, EIs::Free);
	Put(TEXT("wall"), FVector(-5., -300., 0.), FVector(8., 300., 300.));
	Is(TEXT("a wall through the chair"), Chair, EIs::Blocked);

	// The book: asked once, blocked ones not given out, the next one taken instead.
	FSpaceSmartObjectRegistry Book;
	FString Why;
	if (TestTrue(TEXT("registry loads"), Book.LoadFromFile(FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath(), &Why)))
	{
		int32 Asked = 0;
		Book.SetRoom([&Asked](FSpaceSmartObjectClaim& Place, TFunctionRef<bool(const FVector&)>) -> TOptional<bool> { ++Asked; return Place.EntryStandWorldCm.X > 500.; });
		for (const double X : {0., 1000.}) { Book.RegisterSitePropInstance(TEXT("yard"), INDEX_NONE, TEXT("mkl_vending_dispenser_unit"), FTransform(FVector(X, 0., 0.)), true); }
		FSpaceSmartObjectClaim Got;
		TestTrue(TEXT("the free one further off is given"), Book.ClaimNearestSlot(FVector::ZeroVector, 50.f, ESpaceSmartSlotKind::StandKioskBrowse, 7, Got) && Got.EntryStandWorldCm.X > 500.);
		TestEqual(TEXT("two were asked"), Asked, 2);
		FSpaceSmartObjectClaim None;
		TestFalse(TEXT("nothing left for a second one"), Book.ClaimNearestSlot(FVector::ZeroVector, 50.f, ESpaceSmartSlotKind::StandKioskBrowse, 8, None));
		TestEqual(TEXT("and nobody asked again"), Asked, 2);
	}

	Clear();
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

#endif
