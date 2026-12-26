#include "SpaceWyvernFinish.h"

#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceShip.h"
#include "SpaceWyvernAero.h"
#include "SpaceWyvernAttitude.h"
#include "SpaceWyvernGlass.h"
#include "SpaceWyvernLift.h"
#include "SpaceWyvernNavigator.h"
#include "SpaceWyvernSecond.h"

namespace
{
	// The lower six floats are reserved by the common architectural
	// material. Keep this bank private to the painted components.
	constexpr int32 WeatherOffset = 8;
	constexpr int32 FinishRoleIndex = 12;
	enum class EFinishRole { Skin, Grip, Seat, Console, Cover, VaneTop, VaneBottom, GateUpper, GateLower, PanelPort, PanelStarboard };
}

TSharedPtr<FSpaceWyvernFinish> FSpaceWyvernFinish::Build(ASpaceShip& Ship)
{
	static const bool bPlain = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernFinish"));
	if (bPlain || Ship.bShell || !Ship.Hull || !Ship.bWyvernRefit) { return nullptr; }

	// Resolve the complete palette before assigning any slots. An older
	// cook, or a partial art install, keeps the existing PBR finish.
	TMap<FName,UMaterialInterface*> Palette;
	for (const TCHAR* Pigment : {TEXT("Keel"),TEXT("Slate"),TEXT("Wave"),TEXT("Ceramic"),TEXT("Copper"),
		TEXT("Seal"),TEXT("Carbon"),TEXT("Steel"),TEXT("Bronze")})
	{
		const FString Asset = FString(TEXT("MI_Wyv_Worn_"))+Pigment;
		const FString Package = FString(TEXT("/Game/Art/Ships/V7/Wyvern/Refit/Finish/"))+Asset;
		if (!FPackageName::DoesPackageExist(Package)) { return nullptr; }
		const FString Path = Package+TEXT(".")+Asset;
		auto* Coating = LoadObject<UMaterialInterface>(nullptr,*Path);
		if (!Coating) { return nullptr; }
		Palette.Add(FName(*(FString(TEXT("MI_Wyv_"))+Pigment)),Coating);
	}

	auto Kit = MakeShared<FSpaceWyvernFinish>();
	const auto Apply = [&Palette,&Kit](UStaticMeshComponent* Part, EFinishRole Role)
	{
		if (!Part) { return; }
		if (Role==EFinishRole::Grip || Role==EFinishRole::Seat || Role==EFinishRole::Console) { wyvern2::Inside(Part); }
		int32 Slots = 0;
		for (int32 Index = 0; Index<Part->GetNumMaterials(); ++Index)
		{
			const auto* Before = Part->GetMaterial(Index);
			if (!Before) { continue; }
			if (auto* Replacement = Palette.FindRef(Before->GetFName()))
			{
				Part->SetMaterial(Index,Replacement);
				++Slots;
			}
		}
		if (Slots==0) { return; }
		Part->SetCustomPrimitiveDataFloat(FinishRoleIndex,static_cast<float>(Role));
		if (Role==EFinishRole::Skin || Role>=EFinishRole::Cover)
		{
			Kit->Outside.Add(Part);
			Kit->Painted += Slots;
		}
		else { Kit->Trim += Slots; }
	};
	Apply(Ship.Hull,EFinishRole::Skin);
	if (Kit->Painted==0) { return nullptr; }
	Apply(Ship.PortSpoiler,EFinishRole::Skin);
	Apply(Ship.StarboardSpoiler,EFinishRole::Skin);
	Apply(Ship.ServiceDoor,EFinishRole::Cover);
	if (const auto* Assembly = Ship.AeroEquipment())
	{
		Apply(Assembly->Foils(),EFinishRole::Skin);
		Apply(Assembly->PressureSkin(),EFinishRole::Skin);
		Apply(Assembly->Gate(0),EFinishRole::GateUpper);
		Apply(Assembly->Gate(1),EFinishRole::GateLower);
		Apply(Assembly->Radiator(0),EFinishRole::PanelPort);
		Apply(Assembly->Radiator(1),EFinishRole::PanelStarboard);
		Apply(Assembly->Dash(),EFinishRole::Console);
		for (int32 I=0; I<2; ++I)
		{
			Apply(Assembly->Vane(I,0),EFinishRole::VaneTop);
			Apply(Assembly->Vane(I,1),EFinishRole::VaneBottom);
			Apply(Assembly->Cursor(I),EFinishRole::Console);
		}
	}
	// (Racks, pipes and lettering of a hand's size: the seams of the hull plating ran straight across them.)
	Apply(Ship.ServiceBody,EFinishRole::Console);
	Apply(Ship.WyvernChair,EFinishRole::Seat);
	if (const auto* Port=Ship.NavigatorEquipment())
	{
		Apply(Port->Desk(),EFinishRole::Console);
		Apply(Port->Tablet(),EFinishRole::Console);
		Apply(Port->Chair(),EFinishRole::Seat);
	}
	Apply(Ship.WyvernStick,EFinishRole::Grip);
	Apply(Ship.WyvernThrottle,EFinishRole::Grip);
	Apply(Ship.WyvernBurnGate,EFinishRole::Grip);
	Apply(Ship.WyvernHoldKey,EFinishRole::Grip);
	Apply(Ship.WyvernStops,EFinishRole::Console);
	Apply(Ship.WyvernBank,EFinishRole::Console);
	if (const auto* Glass = Ship.GlassEquipment()) { Apply(Glass->Brow(),EFinishRole::Console); }
	if (const auto* Instrument = Ship.AttitudeEquipment())
	{
		Apply(Instrument->Housing(),EFinishRole::Console);
		Apply(Instrument->Shroud(),EFinishRole::Console);
	}
	for (const auto& Cap : Ship.WyvernSwitches) { Apply(Cap,EFinishRole::Console); }
	Kit->Cores.Find(*Ship.Hull);
	UE_LOG(LogTemp,Display,TEXT("[Wyvern] Flight wear installed on %d exterior slots, %d interior slots"),
		Kit->Painted,Kit->Trim);
	return Kit;
}

void FSpaceWyvernFinish::Remove()
{
	// Hull is reused when changing class. BuildParts replaces the mesh
	// and empties override materials separately.
	for (auto& Link : Outside)
	{
		if (auto* Part = Link.Get())
		{
			Part->SetCustomPrimitiveDataVector4f(WeatherOffset,FVector4f(0.f,0.f,0.f,0.f));
			Part->SetCustomPrimitiveDataFloat(FinishRoleIndex,0.f);
		}
	}
	Outside.Reset();
	Cores.Douse();
}

void FSpaceWyvernFinish::Tick(const ASpaceShip& Ship, const double Dt)
{
	spaceflight::finish::Exposure Weather;
	if (const auto* Glass = Ship.GlassEquipment()) { Weather.Air = Glass->Air; }
	else
	{
		Weather.Air.Column = Ship.LeadingEdge().Density;
		Weather.Air.Wind.x = Ship.SpeedMps();
	}
	if (const auto* Lift = Ship.LiftEquipment())
	{
		Weather.Downwash = Lift->Wash();
		Weather.Ground = Lift->WashSurface();
	}
	Weather.Heat = Ship.LeadingEdge().Skin;
	Skin.Tick(Dt,Weather);
	Cores.Tick(Dt, Ship.IsPowerPlantOnline() && !Ship.IsWrecked(), Ship.EngineSpoolProgress(), Ship.IsShieldsOnline() ? FMath::Max(Ship.Shield(), .001) : 0., FMath::Max(Ship.WyvernCoreGlow, 0.f));

	Cooldown -= Dt;
	if (Cooldown>0.) { return; }
	const auto Quantize = [](double Value)
	{
		return static_cast<float>(FMath::RoundToInt(FMath::Clamp(Value,0.,1.)*128.))/128.f;
	};
	const FVector4f Values(Quantize(Skin.Water),Quantize(Skin.Dust),Quantize(Skin.Snow),Quantize(Skin.Heat));
	if (Sent==Values) { return; }
	Sent=Values;
	Cooldown=.082;
	++Broadcasts;
	for (auto& Link : Outside)
	{
		if (auto* Part = Link.Get()) { Part->SetCustomPrimitiveDataVector4f(WeatherOffset,Sent); }
	}
}

bool FSpaceWyvernFinish::InSync() const
{
	if (Outside.IsEmpty() || Broadcasts==0) { return false; }
	for (const auto& Link : Outside)
	{
		const auto* Part = Link.Get();
		if (!Part) { return false; }
		const auto& Floats = Part->GetCustomPrimitiveData().Data;
		for (int32 Channel=0;Channel<4;++Channel)
		{
			// Unreal may leave the all-zero defaults unallocated.
			const int32 Offset=WeatherOffset+Channel;
			const float Value=Floats.IsValidIndex(Offset) ? Floats[Offset] : 0.f;
			if (Value!=Sent[Channel]) { return false; }
		}
	}
	return true;
}

