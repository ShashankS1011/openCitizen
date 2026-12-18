// Smoke-test an Unreal custom material expression with the engine's DXC
// library. No running editor, package writes or graphics device required.
#include <dxc/dxcapi.h>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>

int main(int argc, char** argv)
{
    if (argc != 2) { return 2; }
    std::ifstream shader(argv[1], std::ios::binary);
    if (!shader) { return 3; }
    const std::string source{std::istreambuf_iterator<char>(shader), std::istreambuf_iterator<char>()};
    IDxcCompiler3* compiler = nullptr;
    if (FAILED(DxcCreateInstance(CLSID_DxcCompiler, IID_PPV_ARGS(&compiler)))) { return 4; }
    const DxcBuffer text = {source.data(), source.size(), DXC_CP_UTF8};
    const wchar_t* args[] = {L"-E", L"main", L"-T", L"ps_6_6", L"-HV", L"2021",
                             L"-spirv", L"-fspv-target-env=vulkan1.2", L"-O2"};
    IDxcResult* result = nullptr;
    const HRESULT compiled = compiler->Compile(&text, args, sizeof(args)/sizeof(*args),
                                               nullptr, IID_PPV_ARGS(&result));
    compiler->Release();
    if (FAILED(compiled) || !result) { return 5; }
    IDxcBlobUtf8* errors = nullptr;
    result->GetOutput(DXC_OUT_ERRORS, IID_PPV_ARGS(&errors), nullptr);
    if (errors)
    {
        if (errors->GetStringLength()) { std::fputs(errors->GetStringPointer(), stderr); }
        errors->Release();
    }
    HRESULT status = E_FAIL;
    result->GetStatus(&status);
    result->Release();
    return FAILED(status) ? 1 : 0;
}
