#pragma once

#include "SpaceRainMeter.h"
#include "SpaceSite.h"

class ASpaceGameMode;
class ASpaceShip;
class UPointLightComponent;
struct FSpaceMenuPage;
struct FSpaceRainSound;

// One site owns the two addresses, the active water allotment and the
// physical controls. Workers keep their normal identities and routines.
class FSpaceRainHouse
{
public:
	using FDoc = TSharedPtr<FJsonObject>;
	static TSharedPtr<FSpaceRainHouse> Apply(const FString& Name,const FDoc& Report);
	static bool Fitted(const FSpaceCityBuildingInterior& Unit);
	void Furnish(FSpaceCityInteriorManifest& City);
	void Stream(ASpaceSite& Site,const FSpaceCityBuildingInterior& Unit,double LampScale,
		TArray<TWeakObjectPtr<USceneComponent>>& Components);
	void Tick(ASpaceSite& Site);
	void Cancel();

	static FVector SitePoint(FVector HouseM);
	static FVector Local(const ASpaceSite& Site,FVector WorldCm);
	static FVector World(const ASpaceSite& Site,FVector HouseM);
	static FVector Post(Rain::EPost Role);
	Rain::EPost Worker(const ASpaceNpc& Person,bool bAtDesk=true) const;
	ASpaceNpc* Attendant(const ASpaceSite& Site,Rain::EPost Job) const;
	FString Greeting(const ASpaceNpc& Person) const;
	void Options(ASpaceGameMode& Game,FSpaceMenuPage& Page,ASpaceNpc& Person);
	static ASpaceSite* Focus(const ASpaceCharacter& By,FString& Label);
	static void DrawSlip(const ASpaceGameMode& Game,const ASpaceCharacter& By,const struct FSpacePaint& Paint);
	Rain::EUse Target(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	FString Prompt(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	bool Request(ASpaceSite& Site,ASpaceCharacter& By);

	// Avoid social stops in an active stair. Traversal is always performed
	// by the existing collision-tested pedestrian step.
	bool Passage(const ASpaceSite& Site,FVector FloorCm,bool bTreads=false) const;
	bool LeavePassage(const ASpaceSite& Site,FVector FloorCm,TArray<FVector>& Path) const;
	bool AllowsPause(const ASpaceSite& Site,FVector From,FVector At) const;

	const Rain::Meter& Status() const { return Meter; }
	bool AtPost(int32 Index) const { return Index>=First && Index<First+4; }

private:
	friend struct FSpaceRainTake;
	enum class EPart : uint8 { Flag, Wheel, Shuttle, Clock, Hand, Jaw, Cock, Water, Stream, Fall, Foam, Stamp };
	struct FDisplay
	{
		EPart Part;
		int32 Outlet;
		TWeakObjectPtr<UStaticMeshComponent> Mesh;
	};
	struct FLamp
	{
		bool bExchange;
		FVector SiteM;
		FLinearColor Colour;
		float Lumens,Radius,Source;
	};
	struct FLiveLamp
	{
		TWeakObjectPtr<UPointLightComponent> Lamp;
		int32 Group;
	};
	enum class ETask { Accept, Help, Post, Drink, Cancel, Ask };
	bool Parse(const FDoc& Plan);
	bool Present(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	bool SamePilot(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	void Animate(const ASpaceSite& Site,double Clock);
	void Light(FVector Eye);
	void OnEvent(ASpaceGameMode& Game,const ASpaceSite& Site,Rain::EEvent Event,double T);
	void UpdateAudio(ASpaceSite& Site,const ASpaceCharacter& Walker,FVector Eye,double Clock);
	void StopAudio();
	Rain::Order Quote(const ASpaceSite& Site) const;
	Rain::EEvent Act(ASpaceGameMode& Game,const ASpaceSite& Site,ETask What,
		Rain::EPost Role,ASpaceNpc* Speaker,Rain::Order Offer,double T);
	void Reply(ASpaceGameMode& Game,ETask What,Rain::Order Offer,int32 Version);
	FString Hint() const;
	FString NextRoom(const ASpaceSite& Site,FVector HouseM,double T) const;
	FString Activity() const;
	FString TicketText() const;
	int32 First=INDEX_NONE;
	TArray<FSpaceCityBuildingInterior> Interiors;
	TArray<FLamp> Fixtures;
	TArray<FLiveLamp> Live;
	TArray<FDisplay> Displays;
	TSharedPtr<FSpaceRainSound> Sound;
	TWeakObjectPtr<ASpaceCharacter> Bearer;
	TWeakObjectPtr<ASpaceShip> Ship;
	bool bHadShip=false;
	bool bReadAlbum=false;
	bool bReadPot=false;
	bool bReadGarden=false;
	bool bReadLoom=false;
	int32 Revision=0;
	double LastReminder=0.;
	Rain::EUse LastUse=Rain::EUse::None;
	double UsedAt=-1.;
	double LastLight=-1.;
	double LastDisplay=-1.;
	double WheelAt=-5.;
	double ShuttleAt=-5.;
	double Turned=0.;
	double Treadle=0.;
	Rain::Meter Meter;
};

