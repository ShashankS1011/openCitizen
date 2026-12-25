#include "SpaceWyvernAttitude.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RHIShaderPlatform.h"
#include "SpaceSeatLevel.h"
#include "SpaceShip.h"
#include "SpaceWyvernSecond.h"

namespace
{
	TAutoConsoleVariable<float> WyvernDashBounce(TEXT("space.WyvernDashBounce"), 1.f,
		TEXT("Short-range light from Wyvern displays onto the gloves and switch rails, 0 off to 2 double."));

	const FVector GyroPivot(765.3, 0., 103.4);
	const FQuat GyroMount(FVector::RightVector, spaceflight::instrument::Gauge::MountRad);

	FVector DriftCentre(const spaceflight::instrument::Gauge& Value)
	{
		const auto P = Value.BallCm();
		return GyroPivot + GyroMount.RotateVector(FVector(P.x,P.y,P.z));
	}

	void InstrumentTransform(UStaticMeshComponent* Mesh, const FVector& At, const FQuat& Rot)
	{
		if (Mesh && (!Mesh->GetRelativeLocation().Equals(At, .001)
			|| !Mesh->GetRelativeTransform().GetRotation().Equals(Rot, .00006)))
		{
			Mesh->SetRelativeLocationAndRotation(At, Rot, false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
}

void FSpaceWyvernAttitude::ConfigureInstrumentRaster(UStaticMeshComponent& Part)
{
	static const bool bTest = FParse::Param(FCommandLine::Get(),TEXT("WyvernInstrumentRaster"));
	if (!bTest) { return; }
	const UStaticMesh* Model = Part.GetStaticMesh();
	if (!IsValid(Model)) { return; }

	// Test the conventional velocity path on the fine cockpit scales only.
	// Keep the normal proxy if a target platform didn't cook a usable fallback.
	const IConsoleVariable* Mode = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite.ProxyRenderMode"));
	const int32 Triangles = Model->GetNumTriangles(0);
	const bool bFallback = Mode && Mode->GetInt()==0 && Triangles>0 && Model->HasValidRenderData(true,0)
		&& Model->HasValidNaniteData() && Model->HasNaniteFallbackMesh(GMaxRHIShaderPlatform);
	if (bFallback) { Part.SetForceDisableNanite(true); }
	UE_LOG(LogTemp,Display,TEXT("[WyvernRaster] %s fallback=%d triangles=%d"),*Model->GetName(),int32(bFallback),Triangles);
}

TSharedPtr<FSpaceWyvernAttitude> FSpaceWyvernAttitude::Build(USceneComponent& Console, TFunctionRef<UStaticMesh*(const TCHAR*)> Load)
{
	static const bool bOmit = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernAttitude"));
	if (bOmit || !Console.GetOwner()) { return {}; }
	const TCHAR* Suffix[] = {TEXT("horizon"), TEXT("index"), TEXT("drift"), TEXT("attitude"), TEXT("brow")};
	static_assert(UE_ARRAY_COUNT(Suffix) == Parts);
	UStaticMesh* Models[Parts];
	for (int32 I=0; I<Parts; ++I)
	{
		Models[I] = Load(Suffix[I]);
		if (!Models[I]) { return {}; }
	}

	const auto Rig = MakeShared<FSpaceWyvernAttitude>();
	for (int32 I=0; I<Parts; ++I)
	{
		auto* Part = NewObject<UStaticMeshComponent>(Console.GetOwner());
		Part->SetupAttachment(&Console);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetStaticMesh(Models[I]);
		ConfigureInstrumentRaster(*Part);
		if (I == Globe || I == Card || I == Ball)
		{
			Part->SetRelativeLocationAndRotation(I == Ball ? DriftCentre(Rig->Instrument) : GyroPivot, GyroMount);
		}
		// No shadow-map invalidation from the miniature gimbals.
		Part->SetCastShadow(false);
		Part->bAffectDynamicIndirectLighting = false;
		Part->bAffectDistanceFieldLighting = false;
		Part->RegisterComponent();
		Rig->Meshes[I] = Part;
	}

	const struct { ELight Light; EPart Part; const TCHAR *Says, *Paint; } Circuits[] = {
		{Sky, Globe, TEXT("sky"), TEXT("MI_Wyv_Drive")}, {Earth, Globe, TEXT("ground"), TEXT("MI_Wyv_Amber")}, {Reference, Case, TEXT("aircraft index"), TEXT("MI_Wyv_Port")},
		{Stencil, Globe, TEXT("pitch marks"), TEXT("MI_Wyv_Cool")}, {Incandescent, Case, TEXT("bank scale"), TEXT("MI_Wyv_Lamp")}, {Hold, Brow, TEXT("hold"), TEXT("MI_Wyv_Lock")},
		{Terrain, Brow, TEXT("terrain"), TEXT("MI_Wyv_Port")}, {Gear, Brow, TEXT("gear"), TEXT("MI_Wyv_Stbd")}, {Heat, Brow, TEXT("heat"), TEXT("MI_Wyv_Amber")}};
	for (const auto& Each : Circuits) { wyvern2::Bound(Rig->Bind(Each.Light,Each.Part,Each.Paint), TEXT("horizon"), Each.Says, Each.Paint); }
	for (int32 Side=0; Side<2; ++Side)
	{
		auto* Lamp = NewObject<UPointLightComponent>(Console.GetOwner());
		Lamp->SetupAttachment(&Console);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetRelativeLocationAndRotation(FVector(714.,Side ? 23. : -23.,106.), FRotator(0.,90.,0.));
		Lamp->SetIntensityUnits(ELightUnits::Lumens);
		Lamp->SetIntensity(0.f);
		Lamp->SetAttenuationRadius(72.f);
		Lamp->SetSourceRadius(8.f);
		Lamp->SetSourceLength(19.f);
		Lamp->SetCastShadows(false);
		Lamp->SetSpecularScale(.23f);
		Lamp->MaxDrawDistance = 2600.f;
		Lamp->SetVisibility(false);
		Lamp->RegisterComponent();
		Rig->Panels[Side] = Lamp;
	}
	return Rig;
}

void FSpaceWyvernAttitude::Remove()
{
	for (auto& Mesh : Meshes) { if (Mesh.IsValid()) { Mesh->DestroyComponent(); } }
	for (auto& Panel : Panels) { if (Panel.IsValid()) { Panel->DestroyComponent(); } }
}

bool FSpaceWyvernAttitude::Bind(ELight Light, EPart Part, FName Slot)
{
	auto* Source = Meshes[Part].Get();
	for (int32 K=0; K<Source->GetNumMaterials(); ++K)
	{
		if (!Source->GetMaterial(K) || Source->GetMaterial(K)->GetFName()!=Slot) { continue; }
		auto* Dynamic = Source->CreateDynamicMaterialInstance(K);
		if (!Dynamic) { return false; }
		// Matte enamel under the index. Keep sun glints on the fixed
		// metal rim and off the moving graduation lines at high bank.
		if (Light==Sky || Light==Earth || Light==Stencil || Light==Incandescent)
		{
			Dynamic->SetScalarParameterValue(TEXT("Roughness"),.74f);
			Dynamic->SetScalarParameterValue(TEXT("Metallic"),0.f);
			Dynamic->SetScalarParameterValue(TEXT("BaseColorScale"),Light==Sky || Light==Earth ? .041f : .148f);
		}
		else
		{
			// The glossier signal lenses must not override the pitch ladder's enamel.
			Dynamic->SetScalarParameterValue(TEXT("BaseColorScale"),.16f);
			Dynamic->SetScalarParameterValue(TEXT("Roughness"),.58f);
		}
		Lenses[Light] = Dynamic;
		if (Light == Stencil || Light == Incandescent)
		{
			// One pair of backlights feeds all five instrument pieces.
			for (const auto& Mesh : Meshes)
			{
				for (int32 J=0; J<Mesh->GetNumMaterials(); ++J)
				{
					if (Mesh->GetMaterial(J) && Mesh->GetMaterial(J)->GetFName()==Slot)
					{
						Mesh->SetMaterial(J,Dynamic);
					}
				}
			}
		}
		return true;
	}
	return false;
}

void FSpaceWyvernAttitude::Emit(ELight Light, const FLinearColor& Colour, float Strength)
{
	if (UMaterialInstanceDynamic* Lens = Lenses[Light].Get())
	{
		Lens->SetVectorParameterValue(TEXT("EmissiveColor"), Colour);
		Lens->SetScalarParameterValue(TEXT("EmissiveStrength"), Strength);
	}
}

void FSpaceWyvernAttitude::Indicate(ELight Light, spaceflight::instrument::Signal Status)
{
	using Signal = spaceflight::instrument::Signal;
	switch (Status)
	{
	case Signal::Green: Emit(Light,{.047f,1.f,.47f},2030.f); break;
	case Signal::Cyan: Emit(Light,{.105f,.741f,1.f},1980.f); break;
	case Signal::Amber: Emit(Light,{1.f,.285f,.035f},2510.f); break;
	case Signal::Red: Emit(Light,{1.f,.043f,.014f},3390.f); break;
	default: Emit(Light,{.221f,.326f,.396f},Status == Signal::Standby ? 231.f : 0.f); break;
	}
}

void FSpaceWyvernAttitude::Illuminate(const ASpaceShip& Ship)
{
	const bool bOn = Ship.IsPowerPlantOnline() && !Ship.IsWrecked();
	const int32 LightsMode = bOn ? Ship.CabinLightMode() : -2;
	const bool bRed = LightsMode == 2;
	const bool bChange = Setting != LightsMode;
	if (bChange)
	{
		Setting = LightsMode;
		// Match the two live displays. The pitch ladder remains visible
		// through a full roll. Amber picks out the fixed aircraft index.
		Emit(Sky,{.018f,.368f,.78f},!bOn ? 0.f : bRed ? 153.f : 309.f);
		Emit(Earth,{.035f,.132f,.253f},!bOn ? 0.f : bRed ? 54.f : 119.f);
		Emit(Reference,wyvern2::Calm() ? wyvern2::WarmWhite : FLinearColor(1.f,.385f,.057f),bOn ? 2450.f : 0.f);
		Emit(Stencil,bRed ? FLinearColor(1.f,.351f,.133f) : FLinearColor(.504f,.914f,1.f),bOn ? 1840.f : 0.f);
		Emit(Incandescent,bRed ? FLinearColor(1.f,.484f,.176f) : FLinearColor(.715f,.945f,1.f),bOn ? 1810.f : 0.f);
	}
	const float Gain = FMath::Clamp(WyvernDashBounce.GetValueOnGameThread(),0.f,2.f);
	const float Lumens = bOn ? FSpaceSeatLevel::Share()*Gain*(bRed ? 640.f : LightsMode == 0 ? 840.f : 2040.f) : 0.f;
	if (bChange || Lumens != BounceLumens)
	{
		BounceLumens = Lumens;
		for (const auto& Panel : Panels)
		{
			if (!Panel.IsValid()) { continue; }
			Panel->SetLightColor(bRed ? FLinearColor(1.f,.12f,.066f) : wyvern2::Calm() ? FLinearColor(.80f,.92f,1.f) : FLinearColor(.474f,.806f,1.f));
			Panel->SetIntensity(Lumens);
			Panel->SetVisibility(Lumens > 0.f);
		}
	}
	const auto State = spaceflight::instrument::Windows::Read(bOn, Ship.Handling().HoldMps > 0.,
		Ship.IsGearDown(), Ship.IsGearUp(), Ship.GroundProfile(), Ship.LeadingEdge());
	if (bChange || !(State == Annunciators))
	{
		Indicate(Hold, State.Hold);
		Indicate(Terrain, State.Terrain);
		Indicate(Gear, State.Gear);
		Indicate(Heat, State.Heat);
		Annunciators = State;
	}
}

void FSpaceWyvernAttitude::Tick(const ASpaceShip& Ship, const FVector& Vertical, double Dt)
{
	Instrument.Read(Dt, {Vertical.X, Vertical.Y, Vertical.Z}, Ship.SpeedMps(), Ship.Handling().SlipRad, Ship.IsLanded());
	const FQuat Roll = GyroMount * FQuat(FVector::ForwardVector,Instrument.BankRad);
	InstrumentTransform(Meshes[Globe].Get(),GyroPivot,Roll * FQuat(FVector::RightVector,-Instrument.PitchRad));
	InstrumentTransform(Meshes[Card].Get(),GyroPivot,Roll);
	InstrumentTransform(Meshes[Ball].Get(),DriftCentre(Instrument),GyroMount);
	Illuminate(Ship);
}

double FSpaceWyvernAttitude::GlobeErrorDeg() const
{
	if (!Meshes[Globe].IsValid()) { return 180.; }
	const auto Pose = Meshes[Globe]->GetRelativeTransform().GetRotation();
	const auto Want = GyroMount * FQuat(FVector::ForwardVector,Instrument.BankRad)
		* FQuat(FVector::RightVector,-Instrument.PitchRad);
	return FMath::RadiansToDegrees(Pose.AngularDistance(Want));
}

double FSpaceWyvernAttitude::BallErrorCm() const
{
	if (!Meshes[Ball].IsValid()) { return 100.; }
	return FVector::Distance(Meshes[Ball]->GetRelativeLocation(),DriftCentre(Instrument));
}
