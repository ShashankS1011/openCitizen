// What befalls places, a few times a week across the galaxy: outbreaks (four times the medicine wanted, and people lost
// without it), accidents at works (some of a place's works wrecked), bumper harvests (its farms make half as much again
// for a few days), and finds (a field's seams turn out richer than thought). Each changes what a place makes or needs,
// and so what is carried where and what relief is posted; each is news.

#include "SpaceWorld.h"

#include "SpaceEconomy.h"
#include "SpaceFactions.h"

namespace SpaceEventsPart
{
	constexpr double EvDay = FSpaceEconomy::DaySeconds;
	const TCHAR* Sicknesses[] = {TEXT("Vell fever"), TEXT("the grey cough"), TEXT("dock lung"), TEXT("Hollis pox"), TEXT("the shakes"), TEXT("rad sickness")};
}

void FSpaceWorld::Events(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	using namespace SpaceEventsPart;
	for (FSpaceSettlement& Town : Towns)
	{
		const FString Here = NameOf(Town.Place);
		// An outbreak: likelier where many live close, or are going hungry.
		const double Crowded = FMath::Min(Town.Population / 120.0, 1.0);
		const double Hungry = FMath::Max(Town.Short[static_cast<int32>(ESpaceGood::Produce)], Town.Short[static_cast<int32>(ESpaceGood::Water)]);
		if (Clock >= Town.SickUntil && Chance() < 0.004 + 0.006 * Crowded + 0.02 * Hungry)
		{
			Town.SickUntil = Clock + EvDay * (3.0 + 4.0 * Chance());
			Town.Sickness = Sicknesses[Roll() % UE_ARRAY_COUNT(Sicknesses)];
			++OutbreakCount;
			Tell(FString::Printf(TEXT("An outbreak of %s at %s: medicine is wanted there, and badly."), *Town.Sickness, *Here), Clock, Town.Place, Factions);
		}
		// An accident at its works: one kind of them, a third wrecked.
		if (Chance() < 0.004)
		{
			int32 Kind = -1;
			for (int32 Try = 0; Try < 6 && Kind < 0; ++Try)
			{
				const int32 Pick = static_cast<int32>(Roll() % static_cast<uint32>(ESpaceWorks::Count));
				Kind = Town.Works[Pick] > 0.5 ? Pick : -1;
			}
			if (Kind >= 0)
			{
				Town.Works[Kind] *= 0.67;
				Tell(FString::Printf(TEXT("An accident at %s's %s: a third of them are wrecked."), *Here, *FString(WorksInfo(static_cast<ESpaceWorks>(Kind)).Name).ToLower()), Clock, Town.Place, Factions);
			}
		}
		// A bumper harvest.
		if (Town.Works[static_cast<int32>(ESpaceWorks::Farm)] > 2.0 && Clock >= Town.PlentyUntil && Chance() < 0.01)
		{
			Town.PlentyUntil = Clock + EvDay * (2.0 + 2.0 * Chance());
			Tell(FString::Printf(TEXT("A bumper harvest at %s: produce is cheap there for a few days."), *Here), Clock, Town.Place, Factions);
		}
	}
	// A find: a field's seams richer than anyone thought.
	for (FSpaceField& Rocks : Drifts)
	{
		if (Chance() < 0.006)
		{
			const int32 Good = Rocks.Rich[static_cast<int32>(ESpaceGood::Lumenite)] > 0.0 && Chance() < 0.4 ? static_cast<int32>(ESpaceGood::Lumenite) : static_cast<int32>(ESpaceGood::Ferrite);
			if (Rocks.Rich[Good] > 0.0)
			{
				Rocks.Rich[Good] *= 1.3;
				Rocks.Reserve[Good] += Rocks.Rich[Good] * 0.3;
				Tell(FString::Printf(TEXT("A rich seam of %s found in %s: the miners are heading there."), *FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Good)).Name).ToLower(), *NameOf(Rocks.Place)),
					Clock, Rocks.Place, Factions);
			}
		}
	}
}
