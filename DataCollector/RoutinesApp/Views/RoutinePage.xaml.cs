using static Android.Content.ClipData;
namespace RoutinesApp.Views;

[QueryProperty(nameof(RoutineId), nameof(RoutineId))]
public partial class RoutinePage : ContentPage
{
    string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    public string RoutineId
    {
        set { LoadRoutine(appDataPath, value); }
    }

    public RoutinePage()
    {
        InitializeComponent();

        string id = $"{Path.GetRandomFileName()}";
        LoadRoutine(appDataPath, id);
    }

    private void LoadRoutine(string appDataPath, string id)
    {
        string filePath = GetFilePath(id);

        Models.Routine routineModel = new Models.Routine();
        routineModel.Id = id;

        if (File.Exists(filePath))
        {
            routineModel.LastModified = File.GetCreationTime(filePath);
            routineModel.Name = File.ReadAllText(filePath);
        }

        BindingContext = routineModel;
    }

    private async void SaveButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            File.WriteAllText(GetFilePath(routine.Id), routine.Name);
        }            

        await Shell.Current.GoToAsync("..");
    }

    private async void DeleteButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            // Delete the file.
            string filePath = GetFilePath(routine.Id);
            if (File.Exists(filePath))
                File.Delete(filePath);
        }

        await Shell.Current.GoToAsync("..");
    }

    private string GetFilePath(string id)
    {
        return Path.Combine(appDataPath, $"{id}.routines.txt");
    }
}