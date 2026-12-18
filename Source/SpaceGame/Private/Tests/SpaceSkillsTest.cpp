// The player's skills: learnt by doing, each level dearer than the last, kept through a save.
#if WITH_DEV_AUTOMATION_TESTS

#include "Dom/JsonObject.h"
#include "Misc/AutomationTest.h"
#include "SpaceSkills.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceSkillsTest, "SpaceGame.Skills", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceSkillsTest::RunTest(const FString& Parameters)
{
	FSpaceSkills Skills;
	TestEqual(TEXT("everything starts at nought"), Skills.Level(ESpaceSkill::Gunnery), 0);
	for (int32 Level = 1; Level < FSpaceSkills::MaxLevel; ++Level)
	{
		TestTrue(FString::Printf(TEXT("level %d is dearer than level %d"), Level + 1, Level),
			FSpaceSkills::Threshold(Level + 1) - FSpaceSkills::Threshold(Level) > FSpaceSkills::Threshold(Level) - FSpaceSkills::Threshold(Level - 1));
	}
	const FString Said = Skills.Gain(ESpaceSkill::Gunnery, FSpaceSkills::Threshold(1) + 1.0);
	TestEqual(TEXT("a ship's worth of hits raises gunnery a level"), Skills.Level(ESpaceSkill::Gunnery), 1);
	TestTrue(FString::Printf(TEXT("and the player is told (%s)"), *Said), Said.Contains(TEXT("GUNNERY RISES TO 1")));
	TestTrue(TEXT("nothing is said for experience short of a level"), Skills.Gain(ESpaceSkill::Trading, 1.0).IsEmpty());
	Skills.Gain(ESpaceSkill::Piloting, 1.0e9);
	TestEqual(TEXT("ten is the most"), Skills.Level(ESpaceSkill::Piloting), int32(FSpaceSkills::MaxLevel));
	FSpaceSkills Again;
	Again.Load(Skills.Save());
	TestEqual(TEXT("kept through a save"), Again.Level(ESpaceSkill::Gunnery), 1);
	return true;
}

#endif
