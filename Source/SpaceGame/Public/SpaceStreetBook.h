#pragma once

#include <cmath>

// One visitor's keepsakes, independent of the lifetime of the Meridian
// actor, their current ship, and the open physical task in each room.
// A checkout offer, an unprinted sheet, or the position of a van is not
// a keepsake and cannot survive an unload.
struct FSpaceStreetBook
{
	enum class EMemory : int { Edition=1, Blend=2, Receipt=4, Letter=8 };

	bool Has(EMemory Mark) const { return (Bits & static_cast<int>(Mark))!=0; }
	void Remember(EMemory Mark) { Bits|=static_cast<int>(Mark); }
	int Save() const { return Bits; }
	void Restore(double Saved)
	{
		Bits=std::isfinite(Saved) && Saved>=.0 && Saved<=15. && Saved==std::floor(Saved)
			? static_cast<int>(Saved) : 0;
	}

	// Old saves simply have no keepsakes. Write into an existing document
	// as well as a fresh one, so a fresh start cannot inherit a prior key.
	template<class TDocument, class TName>
	void WriteJson(TDocument& Record,const TName& Key) const
	{
		Record.RemoveField(Key);
		if (Bits) { Record.SetNumberField(Key,Bits); }
	}
	template<class TDocument, class TName>
	void ReadJson(const TDocument* Record,const TName& Key)
	{
		double Number=.0;
		Restore(Record && Record->TryGetNumberField(Key,Number) ? Number : .0);
	}

private:
	int Bits=0;
};
