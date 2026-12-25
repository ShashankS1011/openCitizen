#include "Misc/AutomationTest.h"
#include "SpaceMetaHuman.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceMetaHumanBuildTest, "SpaceGame.MetaHuman.NoHeavyBuild", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)

/** Whatever the trade, listed or not, nobody gets one of the two heavy builds, close up or in the distance. */
bool FSpaceMetaHumanBuildTest::RunTest(const FString& Parameters)
{
	int32 Asked = 0, Heavy = 0;
	for (const TCHAR* Trade : SpaceMetaHuman::Trades())
	{
		for (int32 Try = 0; Try < 160; ++Try)
		{
			// The first two are the dockhands who had one.
			const int32 Seed = Try == 0 ? 2139357645 : Try == 1 ? -1730222223 : static_cast<int32>(7919u+static_cast<uint32>(Try)*2654435761u);
			++Asked;
			if (SpaceMetaHuman::HeadOf(Trade, Seed).Contains(TEXT("Heavyset")) || SpaceMetaHuman::StreetFigure(Trade, Seed, TEXT("meridian")).Contains(TEXT("heavyset")))
			{
				if (++Heavy < 6) { AddError(FString::Printf(TEXT("%s %d has a heavy build"), Trade, Seed)); }
			}
		}
	}
	TestTrue(TEXT("Twelve thousand people asked"), Asked >= 12000);
	TestEqual(TEXT("People of a heavy build"), Heavy, 0);
	return true;
}

#endif
