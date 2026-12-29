using UnrealBuildTool;

public class WillRockEditorTarget : TargetRules
{
    public WillRockEditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.Add("WillRock");
    }
}
