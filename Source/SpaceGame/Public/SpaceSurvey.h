#pragma once

#include "CoreMinimal.h"
#include "SpaceSurveyLock.h"

class FJsonObject;
class APlanetActor;

namespace SpaceSurvey
{
	struct FSite
	{
		FString Biome;
		uint32 Seed = 0;
		FVector PositionM = FVector::ZeroVector; // body-relative, survives world origin changes
		double ElevationM = 0.;
		double TemperatureC = 0.;
		double Slope = 0.;
		double WindMps = 0.;
		int32 Day = 0;
		double WasM = 0.; // read on a world of this radius that is larger today: still to be brought onto its land (FBook::OntoTheLand)

		bool Valid() const;
		FString Region() const;
		FString Habitat() const;
		FString Coordinates() const;
	};

	struct FEntry
	{
		FSite First;
		TOptional<FSite> Second;
		int32 Filed = 0;
		int32 Count() const { return Second ? 2 : 1; }
		int32 Due() const { return Payout(Count(), Filed); }
	};

	/** One record per body and habitat. Filing keeps both physical samples
	 * in the notebook. Incremental payouts survive later visits to a port. */
	struct FBook
	{
		const FEntry* Find(const FSite& Site) const;
		int32 Add(const FSite& Site);

		// A clerk can point out usable ground near the counter. This is
		// only a bearing. Recording a sample anywhere in that habitat counts.
		bool Suggest(const APlanetActor& Body, const FVector& WorldCm, int32 Day);
		const TOptional<FSite>& Lead() const { return Suggested; }
		void Unpin() { Suggested.Reset(); }
		int32 Due() const;
		int32 File();
		int32 Count() const;
		TSharedRef<FJsonObject> Save() const;
		void Load(const TSharedPtr<FJsonObject>& Object);
		const TArray<FEntry>& Entries() const { return Records; }
		/** Sites of a game kept while the worlds were smaller, brought onto the land of this one: with the country they lie in, where that
		 * was carried over (it keeps its distances and directions), or else onto dry ground of the same kind near by. Returns how many. */
		int32 OntoTheLand(const APlanetActor& Body);

	private:
		TArray<FEntry> Records;
		TOptional<FSite> Suggested;
	};
}
