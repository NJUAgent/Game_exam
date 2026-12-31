using System.Reflection;
using MegaCrit.Sts2.Core.Logging;
using MegaCrit.Sts2.Core.Saves;
namespace STS2AIAgent;
// Trusted evaluation only: preserve native save semantics without Steam cloud replacement.
internal static class EvaluationSaveIsolation
{
    internal static void Initialize()
    {
        if (Environment.GetEnvironmentVariable("STS2_GAMEEXAM_LOCAL_SAVES") != "1") return;
        var field = typeof(SaveManager).GetField("_instance", BindingFlags.Static | BindingFlags.NonPublic)
            ?? throw new InvalidOperationException("Native SaveManager singleton changed");
        var local = new GodotFileIo(UserDataPathProvider.GetAccountScopedBasePath(null));
        var instance = field.GetValue(null) ?? throw new InvalidOperationException("SaveManager was not initialized");
        ReplaceStores(instance, local, new HashSet<object>(ReferenceEqualityComparer.Instance));
        Log.Info("[GameExam] Trusted evaluation uses local-only saves; cloud read/write disabled for this process.");
    }
    private static void ReplaceStores(object value, ISaveStore local, HashSet<object> seen)
    {
        if (!seen.Add(value)) return;
        for (Type? type = value.GetType(); type != null; type = type.BaseType)
        foreach (var field in type.GetFields(BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.DeclaredOnly))
        {
            var child = field.GetValue(value);
            if (child is ISaveStore) field.SetValue(value, local);
            else if (child != null && child.GetType().Namespace?.StartsWith("MegaCrit.Sts2.Core.Saves") == true)
                ReplaceStores(child, local, seen);
        }
    }
}
