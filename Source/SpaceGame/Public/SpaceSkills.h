#pragma once

#include "CoreMinimal.h"

class FJsonObject;

/** What the player gets better at by doing it. */
enum class ESpaceSkill : uint8
{
	Piloting,     // flying with hostiles about: the ship turns sharper
	Gunnery,      // ships brought down and shots landed with the ship's guns: they hit harder
	Marksmanship, // shots landed on foot: hand weapons hit harder
	Trading,      // goods bought and sold: the house takes less
	Leadership,   // crews hired, convoys seen through, fleets of one's own: wages cost less, the name grows faster
	Persuasion,   // work done for people, ransoms paid: ransoms cost less, standing rises faster
	Engineering,  // machinery mended by hand: mending goes faster
	Mining,       // ore cut with the ship's laser: the laser cuts faster
	Count,
};

struct FSpaceSkillInfo
{
	const TCHAR* Name;
	const TCHAR* Gives; // what each level does
	const TCHAR* From;  // how it is learnt
};

/**
 * The player's skills: each from 0 to 10, raised by experience from doing the thing (Skyrim and Mount & Blade's way:
 * use, not points spent). Each level is dearer than the last.
 */
class SPACEGAME_API FSpaceSkills
{
public:
	enum : int32 { MaxLevel = 10 };

	static const FSpaceSkillInfo& Info(ESpaceSkill Which);
	/** Experience wanted for a level, from nothing. */
	static double Threshold(int32 Level);

	int32 Level(ESpaceSkill Which) const;
	double Experience(ESpaceSkill Which) const { return Xp[static_cast<int32>(Which)]; }
	/** How far toward the next level, 0 to 1. */
	double Progress(ESpaceSkill Which) const;
	/** Learns from doing: returns what to tell the player if a level was reached, else empty. */
	FString Gain(ESpaceSkill Which, double Amount);

	TSharedRef<FJsonObject> Save() const;
	void Load(const TSharedPtr<FJsonObject>& From);

private:
	double Xp[static_cast<int32>(ESpaceSkill::Count)] = {};
};
