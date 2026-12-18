// Opt-in editor/cooker overlay for the large-coordinate lighting trials.
// See Tools/qa/stage_view_shaders.py. No installed shaders are changed.
#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Modules/ModuleManager.h"
#include "ShaderCore.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceViewShaders, Log, All);

namespace
{
void VerifySource(const FString& Path, const FString& Expected)
{
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes, *Path)
        || !FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num()).ToString().Equals(Expected, ESearchCase::IgnoreCase))
    {
        UE_LOG(LogSpaceViewShaders, Fatal, TEXT("Missing or changed file %s. Restage view shaders."), *Path);
    }
}
}

class FSpaceViewShadersModule final : public IModuleInterface
{
public:
    void StartupModule() override
    {
        FString Digest;
        if (!FParse::Value(FCommandLine::Get(), TEXT("-SpaceViewShaders="), Digest))
        {
            return;
        }
        if (Digest.Len() != 40 || Digest.FindLastCharByPredicate([](TCHAR C){ return !FChar::IsHexDigit(C); }) != INDEX_NONE)
        {
            UE_LOG(LogSpaceViewShaders, Fatal, TEXT("Invalid view shader manifest ID"));
        }

        // Use a project path even if a commandlet redirects its user directory.
        const FString Root = FPaths::ProjectDir() / TEXT("Intermediate/SpaceViewShaders") / Digest;
        const FString Manifest = Root / TEXT("sources.txt");
        VerifySource(Manifest, Digest);
        TArray<FString> Rows;
        if (!FFileHelper::LoadFileToStringArray(Rows, *Manifest) || Rows.IsEmpty())
        {
            UE_LOG(LogSpaceViewShaders, Fatal, TEXT("Empty view shader manifest"));
        }
        const FString Original = FPaths::EngineDir() / TEXT("Shaders/Private");
        TMap<FString, FString> Samples;
        int32 Modified = 0;
        for (const FString& Row : Rows)
        {
            TArray<FString> Columns;
            if (Row.ParseIntoArrayWS(Columns) != 3)
            {
                UE_LOG(LogSpaceViewShaders, Fatal, TEXT("Invalid view shader row %s"), *Row);
            }
            const FString& Relative = Columns[2];
            FString Group, Name;
            if (!Relative.Split(TEXT("/"), &Group, &Name) || Relative.Contains(TEXT(".."))
                || (Group != TEXT("Lumen") && Group != TEXT("Nanite")))
            {
                UE_LOG(LogSpaceViewShaders, Fatal, TEXT("Invalid view shader path %s"), *Relative);
            }
            VerifySource(Original / Relative, Columns[0]);
            VerifySource(Root / Relative, Columns[1]);
            if (Columns[0] != Columns[1])
            {
                Samples.Add(Group, Name);
                ++Modified;
            }
        }

        if (Modified == 0)
        {
            UE_LOG(LogSpaceViewShaders, Fatal, TEXT("No view shader changes"));
        }
        for (const auto& Sample : Samples)
        {
            const FString Logical = FString(TEXT("/Engine/Private/")) + Sample.Key;
            const FString Physical = Root / Sample.Key;
            if (AllShaderSourceDirectoryMappings().Contains(Logical))
            {
                UE_LOG(LogSpaceViewShaders, Fatal, TEXT("View shader mapping already exists for %s"), *Logical);
            }
            AddShaderSourceDirectoryMapping(Logical, Physical);
            const FString Resolved = GetShaderSourceFilePath(Logical / Sample.Value);
            if (!FPaths::IsSamePath(Resolved, Physical / Sample.Value))
            {
                UE_LOG(LogSpaceViewShaders, Fatal, TEXT("View shader mapping inactive for %s"), *Logical);
            }
            UE_LOG(LogSpaceViewShaders, Display, TEXT("Resolved %s to %s"), *Logical, *Resolved);
        }
        UE_LOG(LogSpaceViewShaders, Display, TEXT("Verified %d view shader sources, %d changed, manifest %s"),
            Rows.Num(), Modified, *Digest);
    }
};

IMPLEMENT_MODULE(FSpaceViewShadersModule, SpaceViewShaders)
