#include "SpaceVenueWarmup.h"

#include "Engine/StaticMesh.h"
#include "EngineModule.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RenderingThread.h"
#include "RenderUtils.h"
#include "StaticMeshResources.h"

void SpaceVenueWarmup::Entrance(const TCHAR* Folder,std::initializer_list<const TCHAR*> Parts)
{
	static const bool Disabled=FParse::Param(FCommandLine::Get(),TEXT("NoVenuePrefetch"));
	if (Disabled || !FApp::CanEverRender() || !DoesPlatformSupportNanite(GMaxRHIShaderPlatform)) { return; }
	TArray<const Nanite::FResources*> Requests;
	for (const TCHAR* Id:Parts)
	{
		const FString Path=FString::Printf(TEXT("/Game/Art/Modular/%s/SM_%s.SM_%s"),Folder,Id,Id);
		const UStaticMesh* Mesh=FindObject<UStaticMesh>(nullptr,*Path);
		if (!IsValid(Mesh) || !Mesh->HasValidNaniteData()) { continue; }
		auto* Resources=Mesh->GetRenderData()->NaniteResourcesPtr.Get();
		if (Resources) { Requests.AddUnique(Resources); }
	}
	if (Requests.IsEmpty()) { return; }
	// As with the engine's HLOD transition, submit the request before any
	// render-resource releases from a subsequent stream-out. The request
	// queue uses runtime IDs, no retained actor or mesh references.
	UE_LOG(LogTemp,Verbose,TEXT("[venue] warm %s %d entrances"),Folder,Requests.Num());
	ENQUEUE_RENDER_COMMAND(VenueOpening)(
		[Requests=MoveTemp(Requests)](FRHICommandListImmediate&)
		{
			for (const auto* Resource:Requests) { GetRendererModule().PrefetchNaniteResource(Resource,6); }
		});
}
