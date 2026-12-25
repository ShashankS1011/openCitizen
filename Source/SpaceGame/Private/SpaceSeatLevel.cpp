#include "SpaceSeatLevel.h"

#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "SpaceEyeReading.h"
#include "SpaceShip.h"

namespace
{
	struct FPaints
	{
		TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> Near, Far, Fire;
		double SearchS = 0.;
		int32 Told = 0;
	};

	TMap<TWeakObjectPtr<ASpaceShip>, FPaints> Ships;
	constexpr double Noon = 13.3;	// (what SpaceGameMode.cpp gives the eye as its least outside on a clear noon)
	double OutsideEV = Noon, Stops = 0., SeatS = -10., Said = 0.;
	uint64 Frame = 0;

	double Given(const TCHAR* Name, float Else)
	{
		FParse::Value(FCommandLine::Get(), Name, Else);
		return Else;
	}

	void Follow()
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSeatLevel"));
		if (bPrior || Frame == GFrameCounter) { return; }
		Frame = GFrameCounter;
		static const double SeatRef = Given(TEXT("SeatRef="), -13.1f), CabinRef = Given(TEXT("CabinRef="), -10.f);
		FSpaceEyeReading::Begin();
		const double Eye = FSpaceEyeReading::Stops()-FSpaceEyeReading::Opened, Now = FApp::GetCurrentTime();
		const double Dark = FMath::Max(Noon-OutsideEV, 0.);
		const double Want = Eye < -25. ? 0. : FMath::Clamp(Eye-(Now-SeatS < .25 ? SeatRef : CabinRef), 0., Dark);
		// (Slowly, over one to two seconds: a flash, a turn past the sun or the way out of a hangar must not make them pump.)
		Stops = FMath::FInterpTo(Stops, Want, FMath::Min(FApp::GetDeltaTime(), .1), .9);
		if (FMath::Abs(Said-Stops) > 1.5) { Said = Stops; UE_LOG(LogTemp, Display, TEXT("[seat level] down %.1f stops of %.1f, eye at %.2f"), Stops, Dark, Eye); }
	}

	// The parameter is one in every light paint (M_SpaceGame_Emissive) and multiplies what the paint's own code has set.
	void Find(ASpaceShip& Ship, FPaints& Paints)
	{
		Paints.Near.Reset(); Paints.Far.Reset(); Paints.Fire.Reset();
		TInlineComponentArray<UStaticMeshComponent*> Pieces(&Ship);
		for (UStaticMeshComponent* Piece : Pieces)
		{
			for (int32 Slot = 0; Slot < Piece->GetNumMaterials(); ++Slot)
			{
				UMaterialInterface* Look = Piece->GetMaterial(Slot);
				const UMaterial* Base = Look ? Look->GetBaseMaterial() : nullptr;
				static const FName Light(TEXT("M_SpaceGame_Emissive")), Core(TEXT("M_ShipCore")), Fire(TEXT("M_ShipDrive"));
				if (!Base || (Base->GetFName() != Light && Base->GetFName() != Core && Base->GetFName() != Fire)) { continue; }
				// (Of the paints nobody has taken in hand only the light lines: the others are looked for by their names elsewhere.)
				auto* Own = Cast<UMaterialInstanceDynamic>(Look);
				if (!Own && Look->GetName().EndsWith(TEXT("_Faint"))) { Own = Piece->CreateDynamicMaterialInstance(Slot); }
				if (!Own) { continue; }
				const FString Name = Own->Parent ? Own->Parent->GetName() : FString();
				(Name.EndsWith(TEXT("Drive")) || Name.EndsWith(TEXT("Burn")) ? Paints.Fire : Name.EndsWith(TEXT("Port")) || Name.EndsWith(TEXT("Stbd")) ? Paints.Far : Paints.Near).AddUnique(Own);
			}
		}
	}
}

void FSpaceSeatLevel::Outside(const double LeastEV) { OutsideEV = LeastEV; }

// (Deep in the night a little further than the eye opens: the panel nearly black, with small lit marks.)
float FSpaceSeatLevel::Share() { Follow(); return static_cast<float>(FMath::Exp2(-Stops-.14*FMath::Max(Stops-6., 0.))); }

float FSpaceSeatLevel::Afar() { Follow(); return static_cast<float>(FMath::Exp2(-.55*Stops)); }

float FSpaceSeatLevel::Fire()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorJets"));
	if (bPrior) { return Afar(); }
	Follow();
	return static_cast<float>(FMath::Exp2(-1.03*Stops));
}

int32 FSpaceSeatLevel::Step() { Follow(); return FMath::RoundToInt(10.*Stops); }

void FSpaceSeatLevel::Tick(ASpaceShip& Ship, const double Dt, const bool bSeat)
{
	if (bSeat) { SeatS = FApp::GetCurrentTime(); }
	const int32 Now = Step();
	FPaints* Paints = Ships.Find(&Ship);
	if (Now == 0 && (!Paints || Paints->Told == 0)) { return; }
	const APlayerController* Player = Ship.GetWorld()->GetFirstPlayerController();
	FVector Eye = Ship.GetActorLocation();
	FRotator Way;
	if (Player) { Player->GetPlayerViewPoint(Eye, Way); }
	if (FVector::DistSquared(Eye, Ship.GetActorLocation()) > FMath::Square(25000.)) { return; }
	if (!Paints)
	{
		for (auto It = Ships.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
		Paints = &Ships.Add(&Ship);
	}
	// (Paints may be made anew, by a refit or a burnt part.)
	const bool bSearch = (Paints->SearchS -= Dt) <= 0.;
	if (bSearch) { Paints->SearchS = 3.; Find(Ship, *Paints); }
	if (!bSearch && Paints->Told == Now) { return; }
	static const FName Name(TEXT("SeatLevel"));
	for (const auto& Each : Paints->Near) { if (auto* Look = Each.Get()) { Look->SetScalarParameterValue(Name, Share()); } }
	for (const auto& Each : Paints->Far) { if (auto* Look = Each.Get()) { Look->SetScalarParameterValue(Name, Afar()); } }
	for (const auto& Each : Paints->Fire) { if (auto* Look = Each.Get()) { Look->SetScalarParameterValue(Name, Fire()); } }
	if (Paints->Told != Now) { Paints->Told = Now; Ship.ApplyCabinLightState(); }
}
