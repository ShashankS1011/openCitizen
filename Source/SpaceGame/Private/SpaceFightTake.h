#pragma once

#include "CoreMinimal.h"
#include "SpaceChaseShot.h"

class ACameraActor;
class ASpaceBattle;
class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;
class APlanetActor;

/**
 * AutoQA takes of people fighting from behind things, on a cleared landing pad with walls put up for it, and once among the port's own things. Everything they do is their
 * own mind's; the take only puts them there, keeps the ones it films alive, and measures the pose that was drawn.
 */
struct FSpaceFightTake
{
	static void OverLand(AActor& Lens, const FVector& Up); // the film camera never lower than 30 cm over the land
	FString HeroFile;    // the one picture that stands for the scene: taken in the middle of what it is about, not when it is over
	bool bHero = false;
	static constexpr int32 Tall = 789, Low = 790, Corner = 791, Moving = 792, Many = 793, Pressed = 794, Hurt = 795, Town = 796;
	static bool Is(int32 Id) { return Id >= Tall && Id <= Town; }

	void Start(int32 Id, ASpaceGameMode& Game, ASpaceBattle* Battle, APlanetActor* Planet, ASpaceCharacter& Walker, int32 Owner,
		const FVector& CentreCm, const FVector& Ahead, const FVector& Up, const TArray<FVector>& Streets);
	void Step(int32 Id, ACameraActor& Camera, const FString& ShotDir, double Time, double Dt, double Duration);
	bool Finish(int32 Id, const FString& ShotDir, FString& Note);

protected:
	bool Dress(UWorld& World, const FTransform& Where, double WideCm, double DeepCm, double HighCm);
	void Wall(UWorld& World, double AheadCm, double RightCm, double WideCm, double DeepCm, double HighCm, double TurnDeg = 0., bool bSeen = true);
	/** Somewhere in the streets with things to get behind at both ends and a way to see from one to the other. */
	bool FindStreet(ASpaceGameMode& Game, const TArray<FVector>& Around, FVector& From, FVector& To) const;
	bool bSides = false; // the two sides told apart by what they wear: the watch on ours, working clothes on theirs
	ASpaceNpc* Put(ASpaceGameMode& Game, ASpaceBattle* Battle, APlanetActor* Planet, int32 Faction, uint32 Seed, double AheadCm, double RightCm);
	/** From their own side of what they are behind, so that both the waiting and the coming out are seen. */
	bool Beside(ACameraActor& Lens, const ASpaceNpc& Who, double Dt);
	void Clear();
	FVector At(double AheadCm, double RightCm) const { return Middle+Fore*AheadCm+Right*RightCm; }

	FVector Middle = FVector::ZeroVector, Fore = FVector::ForwardVector, Right = FVector::RightVector, Upright = FVector::UpVector;
	TArray<TWeakObjectPtr<AActor>> Walls;
	TArray<TWeakObjectPtr<ASpaceNpc>> Ours, Theirs;
	FString Csv;
	double HeroAt = -1.;
	int32 Frames = 0, Held = 0, Phases[5] = {}, Changes = 0, Last = -1, Shots = 0, Rounds = -1, Through = 0, Astray = 0, ShotsSeen = 0, Sunk = 0, Stills = 0, Dead = 0;
	double PeakHand = 0.; int32 HandSunk = 0; // hands in the wall: told, but nobody fails by it
	FString SinkIn = TEXT("-"); // what was deepest in the wall, and what they were about
	double PeakSlide = 0., PeakSink = 0., PeakGap = 0., SumGap = 0., PeakTurn = 0., PeakNeck = 0., NextShot = 0.;
	int32 GapFrames = 0, Snaps = 0;
	int32 OverFrames = 0;
	double PeakSnap = 0., SnapAt = 0., PeakAgainst = 0.;
	int32 HitsSeen = 0, HitFrame = -100; // rounds that struck them, and when the last did
	TMap<FString, double> HeadFor; // how long the head of each has stood over the low wall they wait behind, seconds
	double PeakHead = -99., HeadLongest = 0., HeadAll = 0.; // the most of it, cm; the longest stretch over 5 cm and all of them
	FString HeadBy;
	int32 Looked = 0, Crossed = 0, Aloft = 0, InFloor = 0, Shown = 0; // of everybody here: rifle levelled at something their chest is turned away from; sat in the floor
	double PeakCross = 0., Lowest = 100.;
	FString CrossBy = TEXT("-");
	FVector WasAt = FVector::ZeroVector;
	FVector HeadWas[2] = {FVector::ZeroVector, FVector::ZeroVector}, HipsWas[2] = {FVector::ZeroVector, FVector::ZeroVector};
	FVector LastFoot[2] = {FVector::ZeroVector, FVector::ZeroVector}, LastFace = FVector::ZeroVector;
	int32 FootDown[2] = {0, 0}; // for how many frames it has stood
	double FootLow[2] = {0., 0.}; // and the lowest it was in them, over where it is to be: a foot that is drawn in the air still does not slide
	TWeakObjectPtr<ASpaceBattle> Guns;
	TWeakObjectPtr<APlanetActor> Ball;
	int32 Sent = 0;      // how many have come since for those who are out of it
	double GoneAt = -1.;
	uint32 StarWas = 0; // whom it looked at the frame before
	int32 StarFrame = 0; // and since when
	bool bStruck = false;
	FSpaceChaseShot Shot;
	FVector SideAt = FVector::ZeroVector, SpotSeen = FVector::ZeroVector;
	FString Where;
};
