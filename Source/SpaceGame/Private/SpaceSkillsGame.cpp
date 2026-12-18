// The player's skills in play: what they learn from, frame by frame, and what they feed (see FSpaceSkills).
#include "SpaceGameMode.h"

#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceMenu.h"
#include "SpaceShip.h"
#include "SpaceUi.h"

bool ASpaceGameMode::IsPlayerCharacter(const ASpaceCharacter* Who) const
{
	return Who && Who == Walker;
}

void ASpaceGameMode::Learn(const ESpaceSkill Which, const double Amount)
{
	Announce(Skill.Gain(Which, Amount));
}

void ASpaceGameMode::TickSkills(const float DeltaSeconds)
{
	// Learnt from the counters of what has been done: goods traded, shots landed, crews hired.
	if (Economy.Traded() > SeenTraded)
	{
		Learn(ESpaceSkill::Trading, (Economy.Traded() - SeenTraded) / 40.0);
		SeenTraded = Economy.Traded();
	}
	if (Ship && Ship->HitsLanded() > SeenHits)
	{
		Learn(ESpaceSkill::Gunnery, (Ship->HitsLanded() - SeenHits) * 1.5);
	}
	SeenHits = Ship ? Ship->HitsLanded() : SeenHits;
	if (Walker && Walker->ShotsLanded() > SeenLanded)
	{
		Learn(ESpaceSkill::Marksmanship, (Walker->ShotsLanded() - SeenLanded) * 3.0);
	}
	SeenLanded = Walker ? Walker->ShotsLanded() : SeenLanded;
	if (Economy.Crew().Num() > SeenCrew)
	{
		Learn(ESpaceSkill::Leadership, (Economy.Crew().Num() - SeenCrew) * 12.0);
	}
	SeenCrew = Economy.Crew().Num();
	// And from the doing itself: flying with hostiles about, mending by hand.
	if (Ship && Battle && Ship->HasPilot() && !Ship->IsLanded() && Battle->Raiders().Num() > 0)
	{
		Learn(ESpaceSkill::Piloting, 0.6 * DeltaSeconds);
	}
	if (Ship && !Ship->MendingWhat().IsEmpty())
	{
		Learn(ESpaceSkill::Engineering, 0.8 * DeltaSeconds);
	}
	// What the skills do, wherever they tell.
	if (Ship)
	{
		Ship->SetPilotSkills(Skill.Level(ESpaceSkill::Piloting), Skill.Level(ESpaceSkill::Gunnery), Skill.Level(ESpaceSkill::Mining));
	}
	Economy.SetDealing(Skill.Level(ESpaceSkill::Trading), Skill.Level(ESpaceSkill::Leadership));
	Sim.SetPlayerSkills(Skill.Level(ESpaceSkill::Leadership), Skill.Level(ESpaceSkill::Persuasion));
}

void ASpaceGameMode::SkillsPage(FSpaceMenuPage& Page)
{
	using namespace SpaceUi;
	Page.Glyph = TEXT("person");
	Page.Subtitle = TEXT("Learnt by doing: each rises from 0 to 10 as you use it, and each level is dearer than the last.");
	Page.Heading(TEXT("skill"), TEXT("each level"), TEXT("level"));
	for (int32 Index = 0; Index < static_cast<int32>(ESpaceSkill::Count); ++Index)
	{
		const ESpaceSkill Which = static_cast<ESpaceSkill>(Index);
		const FSpaceSkillInfo& Info = FSpaceSkills::Info(Which);
		const int32 Level = Skill.Level(Which);
		FSpaceMenuRow& Row = Page.Add(Info.Name, Info.Gives, FString::Printf(TEXT("%d"), Level));
		Row.Glyph = TEXT("star");
		Row.Colour = Level >= 5 ? Amber : Glass;
		Row.Meter = Skill.Progress(Which);
		Row.Hint = FString::Printf(TEXT("learnt from %s: %.0f of %.0f toward the next level"), Info.From, Skill.Experience(Which), FSpaceSkills::Threshold(FMath::Min(Level + 1, int32(FSpaceSkills::MaxLevel))));
	}
}
