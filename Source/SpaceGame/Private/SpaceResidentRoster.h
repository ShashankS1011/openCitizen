#pragma once

// Keep the first appearance seed of the walking population independent
// of extensions to the stationary roster. The original Concord terrace
// posts are appended at load time, after the main JSON report.
namespace SpaceResidentRoster
{
	struct FIndices
	{
		int Base;
		int Original;
		int ShuttleStart;
		int ArcadeStart;
		int StreetStart;
		int GuestStart;
		int GardenStart;
		int MarketStart;
		constexpr FIndices(int Total, int AddedTerrace, int SeededCount, int NewMarket = 0, int NewGarden = 0, int NewGuests = 0, int NewShuttle = 0, int NewArcades = 0, int NewStreet = 0)
			: Base(AddedTerrace <= Total && AddedTerrace >= 0 ? Total-AddedTerrace : Total)
			, Original(SeededCount >= 0 && SeededCount <= Base ? SeededCount : Base)
			, ShuttleStart(NewShuttle >= 0 && NewShuttle <= Base-Original ? Base-NewShuttle : Base)
			, ArcadeStart(NewArcades >= 0 && NewArcades <= ShuttleStart-Original ? ShuttleStart-NewArcades : ShuttleStart)
			, StreetStart(NewStreet >= 0 && NewStreet <= ArcadeStart-Original ? ArcadeStart-NewStreet : ArcadeStart)
			, GuestStart(NewGuests >= 0 && NewGuests <= StreetStart-Original ? StreetStart-NewGuests : StreetStart)
			, GardenStart(NewGarden >= 0 && NewGarden <= GuestStart-Original ? GuestStart-NewGarden : GuestStart)
			, MarketStart(NewMarket >= 0 && NewMarket <= GardenStart-Original ? GardenStart-NewMarket : GardenStart)
		{}

		constexpr int Persistent(int Index) const
		{
			if (Index < Original) { return Index; }
			if (Index >= Base) { return Original+(Index-Base); }
			// These hosts can be installed independently of Capital Quay.
			if (Index >= ShuttleStart) { return 9000+(Index-ShuttleStart); }
			if (Index >= ArcadeStart) { return 10000+(Index-ArcadeStart); }
			if (Index >= StreetStart) { return 11000+(Index-StreetStart); }
			if (Index >= GuestStart) { return 8000+(Index-GuestStart); }
			if (Index >= GardenStart) { return 7000+(Index-GardenStart); }
			if (Index >= MarketStart) { return 6000+(Index-MarketStart); }
			// Leave the 1000+ walking population and original terrace
			// indices intact. Streamed interiors use IDs above ten million.
			return 4000+(Index-Original);
		}
	};
}
