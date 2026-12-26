#include "Misc/AutomationTest.h"
#include "SpaceRampHelp.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceRampHelpTest, "SpaceGame.Ship.RampHelp", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)

bool FSpaceRampHelpTest::RunTest(const FString&)
{
	// As long as they get on, or do not push, or push sideways, nothing happens.
	FSpaceRampHelp Help;
	bool bEver = false;
	for (int32 I = 0; I < 300; ++I) { bEver |= Help.Push(1., 350., 1./60.); }
	for (int32 I = 0; I < 300; ++I) { bEver |= Help.Push(0., 0., 1./60.); }
	for (int32 I = 0; I < 300; ++I) { bEver |= Help.Push(.3, 0., 1./60.); }
	// (Pushing off and on is not pushing for long.)
	for (int32 I = 0; I < 600; ++I) { bEver |= Help.Push(I%60 < 50 ? 1. : 0., 0., 1./60.); }
	TestFalse(TEXT("nobody is carried who does not need it"), bEver);
	double After = 0.;
	Help = {};
	while (After < 5. && !Help.Push(1., 4., 1./60.)) { After += 1./60.; }
	TestTrue(FString::Printf(TEXT("help comes after a second and a half (%.2f s)"), After), FMath::Abs(After-1.5) < .05);
	Help = {};
	After = 0.;
	while (After < 5. && !Help.Push(-1., 4., 1./60.)) { After += 1./60.; }
	TestTrue(TEXT("and on the way out as well"), After < 1.6);
	// Where they stood after the landing in Port Meridian: 32 cm out from the hinge, on the deck's edge.
	TestTrue(TEXT("the place where they were held up"), FSpaceRampHelp::ByHinge(FVector(-.32, 0., -.01), 0., 1.19));
	TestFalse(TEXT("not at the foot of the ramp"), FSpaceRampHelp::ByHinge(FVector(-4.5, 0., -1.45), 0., 1.19));
	TestFalse(TEXT("not under the ship"), FSpaceRampHelp::ByHinge(FVector(0., 0., -1.45), 0., 1.19));
	TestFalse(TEXT("not in the hold"), FSpaceRampHelp::ByHinge(FVector(2., 0., 0.), 0., 1.19));
	// Somebody sits down while they are being carried, and walks again a minute later: that is over, they are not put back at the ramp.
	Help = {};
	double Now = 100.;
	Help.Lapsed(Now, 1./60.);
	Help.Carried = .2;
	Help.Pushed = 1.;
	TestFalse(TEXT("from one frame to the next it goes on"), Help.Lapsed(Now += 1./60., 1./60.));
	TestTrue(TEXT("and they are still carried"), Help.Carried == .2 && Help.Pushed == 1.);
	TestFalse(TEXT("a slow frame is no pause"), Help.Lapsed(Now += .4, .4));
	TestTrue(TEXT("nor does it end the carrying"), Help.Carried == .2);
	TestTrue(TEXT("a minute in a seat is one"), Help.Lapsed(Now += 60., 1./60.));
	TestTrue(TEXT("nobody is carried after it, and the pushing begins anew"), Help.Carried < 0. && Help.Pushed == 0.);
	TestFalse(TEXT("it is said once"), Help.Lapsed(Now += 1./60., 1./60.));
	Help.Carried = .2;
	TestTrue(TEXT("another world, whose clock begins anew, ends it too"), Help.Lapsed(1., 1./60.) && Help.Carried < 0.);
	const TArray<FVector2D> Tries = FSpaceRampHelp::Tries();
	TestTrue(TEXT("the nearest place straight on comes first"), Tries.Num() > 20 && Tries[0].Y == 0. && Tries[0].X < .5);
	for (int32 I = 1; I < Tries.Num(); ++I) { if (Tries[I].X < Tries[I-1].X) { AddError(TEXT("a nearer place comes after a farther one")); break; } }
	return true;
}

#endif
