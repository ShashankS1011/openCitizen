// Optional cooked-data audit. Snapshot only after the frame samples for
// the view have finished, without requesting higher mips or loading assets.
#pragma once
#include "CoreMinimal.h"
#include "Engine/Texture2D.h"
#include "HAL/IConsoleManager.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "PixelFormat.h"
#include "UObject/UObjectIterator.h"

namespace SpaceTextureReview
{
	inline void Capture(const int32 Id, const FString& Directory, const UMaterialInterface* Ground)
	{
		auto Setting=[](const TCHAR* Key)
		{
			const IConsoleVariable* Var=IConsoleManager::Get().FindConsoleVariable(Key);
			return Var ? Var->GetFloat() : -1.f;
		};
		UE_LOG(LogTemp,Display,TEXT("[texels] #%d render=%.1f%% history=%.1f%% max_aniso=%.0f bias=%.3f scene=%.0f sss_half=%.0f"),
			Id,Setting(TEXT("r.ScreenPercentage")),Setting(TEXT("r.TSR.History.ScreenPercentage")),
			Setting(TEXT("r.MaxAnisotropy")),Setting(TEXT("r.Streaming.MipBias")),Setting(TEXT("r.SceneColorFormat")),
			Setting(TEXT("r.SSS.HalfRes")));
		// Include both the effective setting and its source. Hand-set CVars
		// can otherwise override a working scalability menu invisibly.
		for (const TCHAR* Key : {
			TEXT("r.Nanite"), TEXT("r.Nanite.MaxNodes"), TEXT("r.Nanite.MaxCandidateClusters"),
			TEXT("r.Nanite.MaxVisibleClusters"), TEXT("r.Nanite.MaxPixelsPerEdge"), TEXT("r.Nanite.Streaming.StreamingPoolSize"),
			TEXT("r.TextureStreaming"), TEXT("r.Streaming.UseAllMips"), TEXT("r.Streaming.Boost"),
			TEXT("r.Streaming.PoolSize"), TEXT("r.MipMapLODBias"), TEXT("r.VirtualTextures"),
			TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ReflectionQuality"), TEXT("sg.ShadowQuality"),
			TEXT("sg.AntiAliasingQuality"), TEXT("sg.PostProcessQuality"), TEXT("r.TSR.History.ScreenPercentage"),
			TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"),
			TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor"),
			TEXT("r.Lumen.ScreenProbeGather.ScreenTraces.HZBTraversal.FullResDepth"),
			TEXT("r.Lumen.ScreenProbeGather.TracingOctahedronResolution"),
			TEXT("r.Lumen.Reflections.Allow"), TEXT("r.Lumen.Reflections.DownsampleFactor"),
			TEXT("r.LumenScene.SurfaceCache.AtlasSize"), TEXT("r.LumenScene.SurfaceCache.CardMaxResolution"),
			TEXT("r.LumenScene.Radiosity.ProbeSpacing"), TEXT("r.LumenScene.DirectLighting.UpdateFactor"),
			TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving"),
			TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), TEXT("r.Shadow.Virtual.SMRT.SamplesPerRayDirectional"),
			TEXT("r.Shadow.Virtual.SMRT.RayCountLocal"), TEXT("r.Shadow.Virtual.SMRT.SamplesPerRayLocal"),
			TEXT("r.Shadow.RadiusThreshold"), TEXT("r.VolumetricFog.GridPixelSize"), TEXT("r.VolumetricFog.GridSizeZ"),
			TEXT("r.Water.SingleLayer.Reflection"), TEXT("r.SSS.HalfRes"), TEXT("r.SceneColorFormat")})
		{
			if (const IConsoleVariable* Var=IConsoleManager::Get().FindConsoleVariable(Key))
			{
				UE_LOG(LogTemp,Display,TEXT("[lighting] #%d %s=%.5f from=%s"), Id, Key, Var->GetFloat(),
					GetConsoleVariableSetByName(Var->GetFlags()));
			}
		}
		TMap<const UTexture*,FString> Roles;
		if (Ground)
		{
			UE_LOG(LogTemp,Display,TEXT("[texels] #%d ground=%s"),Id,*GetPathNameSafe(Ground->GetMaterial()));
			for (const TCHAR* Key : {TEXT("BiomeSurfD"),TEXT("BiomeSurfN"),TEXT("BiomeSurfORM"),
				TEXT("LooseD"),TEXT("LooseN"),TEXT("LooseORM"),TEXT("ScanOptics"),TEXT("LooseOptics")})
			{
				UTexture* Texture=nullptr;
				if (Ground->GetTextureParameterValue(FMaterialParameterInfo(Key),Texture) && Texture)
				{
					auto& Role=Roles.FindOrAdd(Texture);
					if (!Role.IsEmpty()) { Role+=TEXT("|"); }
					Role+=Key;
				}
			}
			for (const TCHAR* Key : {TEXT("ScanProfile"),TEXT("LooseProfile"),TEXT("OpticalMaps")})
			{
				FLinearColor C;
				if (Ground->GetVectorParameterValue(FMaterialParameterInfo(Key),C))
				{
					UE_LOG(LogTemp,Display,TEXT("[texels] #%d %s=%.5f/%.6f/%.6f"),Id,Key,C.R,C.G,C.B);
				}
			}
		}
		FString Rows=TEXT("path,role,width,height,format,total_mips,resident_mips,bias,srgb,never_stream,filter\n");
		Rows.Reserve(260000);
		int32 Found=0,Reduced=0;
		for (TObjectIterator<UTexture2D> It; It; ++It)
		{
			const UTexture2D* T=*It;
			if (!IsValid(T) || T->HasAnyFlags(RF_ClassDefaultObject|RF_Transient)) { continue; }
			const FString Path=T->GetOutermost()->GetName();
			if ((!Path.StartsWith(TEXT("/Game/")) && !Path.StartsWith(TEXT("/MetaHumanCrowdContent/"))) ||
				Path.Contains(TEXT(","))) { continue; }
			const int32 Total=T->GetNumMips(), Loaded=T->GetNumResidentMips();
			const FString* Role=Roles.Find(T);
			Rows.Appendf(TEXT("%s,%s,%d,%d,%s,%d,%d,%d,%d,%d,%d\n"),*Path,Role ? **Role : TEXT(""),
				T->GetSizeX(),T->GetSizeY(),GetPixelFormatString(T->GetPixelFormat()),
				Total,Loaded,T->GetCachedLODBias(),int32(T->SRGB),int32(T->NeverStream),int32(T->Filter));
			++Found;
			Reduced+=int32(Loaded<Total);
		}
		IFileManager::Get().MakeDirectory(*Directory,true);
		const FString File=Directory/FString::Printf(TEXT("textures_%d.csv"),Id);
		if (FFileHelper::SaveStringToFile(Rows,*File,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
		{
			UE_LOG(LogTemp,Display,TEXT("[texels] #%d loaded=%d below_top=%d under_camera=%d"),Id,Found,Reduced,Roles.Num());
		}
		else
		{
			UE_LOG(LogTemp,Warning,TEXT("[texels] Failed to write %s"),*File);
		}
	}
}
