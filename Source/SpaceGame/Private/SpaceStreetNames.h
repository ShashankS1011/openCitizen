#pragma once

#include "CoreMinimal.h"

/** Names for the passing public, who are in nobody's books: three to a role would put two of the same name at one table. */
namespace SpaceStreetNames
{
	inline FString Pick(const uint32 Seed)
	{
		static const TCHAR* Given[] = {TEXT("Alba"), TEXT("Anton"), TEXT("Bex"), TEXT("Caspian"), TEXT("Chidi"), TEXT("Corin"), TEXT("Dara"), TEXT("Desta"), TEXT("Eilis"),
			TEXT("Emre"), TEXT("Fara"), TEXT("Gil"), TEXT("Hedda"), TEXT("Ilya"), TEXT("Imani"), TEXT("Isko"), TEXT("Jaya"), TEXT("Joss"), TEXT("Kaito"), TEXT("Keir"),
			TEXT("Leocadia"), TEXT("Lior"), TEXT("Maite"), TEXT("Marek"), TEXT("Neve"), TEXT("Nils"), TEXT("Oona"), TEXT("Oskar"), TEXT("Paz"), TEXT("Priya"), TEXT("Rafi"),
			TEXT("Ro"), TEXT("Sachiko"), TEXT("Senna"), TEXT("Tavi"), TEXT("Thandi"), TEXT("Ulla"), TEXT("Vikram"), TEXT("Wren"), TEXT("Yusuf"), TEXT("Zofia")};
		static const TCHAR* Family[] = {TEXT("Adeyemi"), TEXT("Alder"), TEXT("Barros"), TEXT("Bellamy"), TEXT("Castellan"), TEXT("Chau"), TEXT("Darrow"), TEXT("Demir"),
			TEXT("Eklund"), TEXT("Fontaine"), TEXT("Garrick"), TEXT("Haldane"), TEXT("Ibarra"), TEXT("Ishii"), TEXT("Jansson"), TEXT("Kaplan"), TEXT("Kovac"), TEXT("Lachance"),
			TEXT("Lowell"), TEXT("Mbeki"), TEXT("Moreau"), TEXT("Nair"), TEXT("Norling"), TEXT("Obi"), TEXT("Pell"), TEXT("Quintero"), TEXT("Rask"), TEXT("Sandoval"),
			TEXT("Sato"), TEXT("Strand"), TEXT("Tamura"), TEXT("Teague"), TEXT("Uddin"), TEXT("Vance"), TEXT("Wilder"), TEXT("Yilmaz"), TEXT("Zeller")};
		const uint32 Mix = (Seed ^ (Seed >> 15)) * 2246822519u;
		const uint32 Late = (Mix ^ (Mix >> 13)) * 3266489917u;
		return FString::Printf(TEXT("%s %s"), Given[(Late >> 4) % UE_ARRAY_COUNT(Given)], Family[(Late >> 16) % UE_ARRAY_COUNT(Family)]);
	}
}
