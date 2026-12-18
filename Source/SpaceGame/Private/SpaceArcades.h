#pragma once

#include "SpaceArcadeOrder.h"
#include "SpaceSite.h"

class ASpaceGameMode;
class ASpaceShip;
class UPointLightComponent;
struct FSpaceMenuPage;

// One address can be streamed independently of the public clock, the
// merchant's persistent identity, and the pilot's receipt book.
class FSpaceArcades
{
public:
	using FDoc=TSharedPtr<FJsonObject>;
	struct FBranch
	{
		int32 Plot=0;
		FVector Origin=FVector::ZeroVector;
		double Yaw=0.;
		FString Title;
		int32 Left=INDEX_NONE;
		int32 Right=INDEX_NONE;
		int32 Shop(int32 Side) const { return Side<0 ? Left : Right; }
		FVector InSite(FVector P) const { return Origin+P.RotateAngleAxis(Yaw,FVector::UpVector); }
		FVector FromSite(FVector P) const { return (P-Origin).RotateAngleAxis(-Yaw,FVector::UpVector); }
	};
	struct FDesk
	{
		int32 Plot=0;
		int32 Side=0;
		int32 Shop=INDEX_NONE;
		bool Valid() const { return Plot>0 && Side!=0 && FSpaceArcadeCard::Valid(Shop); }
	};

	static TSharedPtr<FSpaceArcades> Apply(const FString& Name,const FString& Directory,
		const FDoc& Report,int32 TerraceCount,int32 ShuttleCount,bool bHotel);
	void Furnish(FSpaceCityInteriorManifest& City);
	void Clock(ASpaceSite& Site,TArray<TObjectPtr<UStaticMeshComponent>>& Parts);
	static bool Fitted(const FSpaceCityBuildingInterior& B) { return B.ShellPartId==TEXT("ap01_markethall"); }
	void Stream(ASpaceSite& Site,const FSpaceCityBuildingInterior& Unit,double LampScale,
		TArray<TWeakObjectPtr<USceneComponent>>& Components);
	void Tick(ASpaceSite& Site);
	void Cancel(bool bLeave=true);
	static ASpaceSite* Focus(const ASpaceCharacter& By,FString& Label);
	static void DrawSlip(const ASpaceGameMode& Game,const ASpaceCharacter& By,const struct FSpacePaint& Paint);
	static FVector SiteM(const ASpaceSite& Site,FVector PositionCm);
	Arcade::EUse Target(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	FString Prompt(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	bool Request(ASpaceSite& Site,ASpaceCharacter& By);
	FDesk Clerk(const ASpaceNpc& Person,bool bAtDesk=true) const;
	bool FreightClerk(const ASpaceNpc& Person,bool bAtDesk=true) const;
	bool AtLocker(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	ASpaceNpc* Attendant(const ASpaceSite& Site,int32 Plot,int32 Side) const;
	FString Greeting(const ASpaceNpc& Person) const;
	void Options(ASpaceGameMode& Game,FSpaceMenuPage& Page,ASpaceNpc& Person);
	const FBranch* Find(int32 Plot) const { return Plots.Find(Plot); }
	int32 AddedResidents=0;

private:
	friend struct FSpaceArcadeTake;
	struct FLamp
	{
		FVector Position;
		FLinearColor Tint;
		float Lumens,Radius,Source;
	};
	enum class EPart { Parcel, Pointer, Car, Hour, Minute };
	struct FDisplay
	{
		EPart Kind;
		int32 Plot;
		int32 Side;
		TWeakObjectPtr<UStaticMeshComponent> Mesh;
	};
	struct FFixture
	{
		int32 Plot;
		FVector Position;
		TWeakObjectPtr<UPointLightComponent> Light;
	};
	enum class ETask { Buy, Cancel, Start, Directions, End, Elsewhere, Stamp, Model };
	bool Read(const FDoc& Plan);
	const FBranch* Near(FVector PointM) const;
	const FBranch* Present(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	bool Customer(const ASpaceSite& Site,const ASpaceCharacter& By,const FDesk& Desk) const;
	bool Current(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	void Retain(const ASpaceSite& Site,const ASpaceCharacter& By);
	void ReleaseOrder();
	void Animate(const ASpaceSite& Site,double Time,bool bRefresh=false);
	void Lighting(const FBranch* At,FVector PositionM);
	Arcade::FOffer Quote(const ASpaceGameMode& Game,const FDesk& Desk) const;
	int32 PressAt(const ASpaceSite& Site,const ASpaceCharacter& By,const FBranch* At) const;
	bool OpenBook(ASpaceSite& Site,ASpaceCharacter& By,const FBranch& At);
	const FBranch* NearestPress(const FVector& FromM,int32 Shop) const;
	void VisitPress(const ASpaceSite& Site,ASpaceCharacter& By,int32 Shop);
	void GuideToPress(const ASpaceSite& Site,const ASpaceCharacter* By,const FSpaceArcadeCard* Card);
	bool PressHint(const ASpaceSite& Site,const ASpaceCharacter& By,FString& Title,FString& Hint,double& Degrees) const;

	struct FBookmark
	{
		int32 Plot=0,Shop=INDEX_NONE;
		TWeakObjectPtr<const ASpaceCharacter> Owner;
		TArray<FVector> Path;
		FVector LastStep=FVector::ZeroVector;
		double Expiry=.0,Since=.0;
		unsigned Session=0;
	};
	FBookmark Bookmark;
	void Reply(ASpaceGameMode& Game,ETask Choice,const Arcade::FOffer& Offer,unsigned Version,unsigned Sale);
	bool Loaded(EPart Part,int32 Plot,int32 Side=0) const;

	TMap<int32,FBranch> Plots;
	TArray<FSpaceCityBuildingInterior> Interiors;
	TArray<FLamp> Fixtures;
	TArray<FFixture> Lights;
	TArray<FDisplay> Displays;
	Arcade::FOrder Order;
	Arcade::FMechanism Machine;
	TWeakObjectPtr<const ASpaceCharacter> Bearer;
	TWeakObjectPtr<ASpaceShip> Ship;
	bool bHadShip=false;
	bool bPoseDirty=true;
	int32 ClockMinute=-1;
	unsigned LastTicket=~0u;
	FVector LastPosition=FVector(1.e8);
};
