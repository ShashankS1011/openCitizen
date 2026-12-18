#include "SpaceSkills.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

namespace
{
	const FSpaceSkillInfo Infos[static_cast<int32>(ESpaceSkill::Count)] = {
		{TEXT("Piloting"), TEXT("the ship turns 3% sharper"), TEXT("flying with hostiles about")},
		{TEXT("Gunnery"), TEXT("the ship's guns hit 4% harder"), TEXT("ships brought down, shots landed")},
		{TEXT("Marksmanship"), TEXT("hand weapons hit 4% harder"), TEXT("shots landed on foot")},
		{TEXT("Trading"), TEXT("the house takes a third of a percent less"), TEXT("goods bought and sold")},
		{TEXT("Leadership"), TEXT("wages 3% lower, renown 5% faster"), TEXT("crews hired, convoys seen through, freighters of your own")},
		{TEXT("Persuasion"), TEXT("ransoms 4% cheaper, standing 5% faster"), TEXT("work done for people, ransoms paid")},
		{TEXT("Engineering"), TEXT("mending goes 8% faster"), TEXT("machinery mended by hand")},
		{TEXT("Mining"), TEXT("the laser cuts 5% faster"), TEXT("ore cut with the ship's laser")},
	};
}

const FSpaceSkillInfo& FSpaceSkills::Info(const ESpaceSkill Which)
{
	return Infos[FMath::Clamp(static_cast<int32>(Which), 0, static_cast<int32>(ESpaceSkill::Count) - 1)];
}

double FSpaceSkills::Threshold(const int32 Level)
{
	return Level <= 0 ? 0.0 : 60.0 * FMath::Pow(static_cast<double>(Level), 1.7);
}

int32 FSpaceSkills::Level(const ESpaceSkill Which) const
{
	const double Has = Xp[static_cast<int32>(Which)];
	int32 Level = 0;
	while (Level < MaxLevel && Has >= Threshold(Level + 1))
	{
		++Level;
	}
	return Level;
}

double FSpaceSkills::Progress(const ESpaceSkill Which) const
{
	const int32 At = Level(Which);
	if (At >= MaxLevel)
	{
		return 1.0;
	}
	const double From = Threshold(At);
	return FMath::Clamp((Xp[static_cast<int32>(Which)] - From) / FMath::Max(Threshold(At + 1) - From, 1.0), 0.0, 1.0);
}

FString FSpaceSkills::Gain(const ESpaceSkill Which, const double Amount)
{
	if (Amount <= 0.0)
	{
		return FString();
	}
	const int32 Before = Level(Which);
	Xp[static_cast<int32>(Which)] += Amount;
	const int32 After = Level(Which);
	return After > Before ? FString::Printf(TEXT("%s RISES TO %d: %s"), *FString(Info(Which).Name).ToUpper(), After, *FString(Info(Which).Gives).ToUpper()) : FString();
}

TSharedRef<FJsonObject> FSpaceSkills::Save() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	TArray<TSharedPtr<FJsonValue>> List;
	for (const double Each : Xp)
	{
		List.Add(MakeShared<FJsonValueNumber>(Each));
	}
	Out->SetArrayField(TEXT("experience"), List);
	return Out;
}

void FSpaceSkills::Load(const TSharedPtr<FJsonObject>& From)
{
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (From.IsValid() && From->TryGetArrayField(TEXT("experience"), List))
	{
		for (int32 Index = 0; Index < List->Num() && Index < static_cast<int32>(ESpaceSkill::Count); ++Index)
		{
			Xp[Index] = (*List)[Index]->AsNumber();
		}
	}
}
