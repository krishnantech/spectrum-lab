using static Android.Content.ClipData;
namespace RoutinesApp.Views;

[QueryProperty(nameof(RoutineId), nameof(RoutineId))]
public partial class RoutinePage : ContentPage
{
    public string RoutineId
    {
        set { LoadRoutine(value); }
    }

    public RoutinePage()
    {
        InitializeComponent();

        string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        string randomFileName = $"{Path.GetRandomFileName()}.routines.txt";

        LoadRoutine(Path.Combine(appDataPath, randomFileName));
    }

    private void LoadRoutine(string fileName)
    {
        Models.Routine routineModel = new Models.Routine();
        routineModel.Id = fileName;

        if (File.Exists(fileName))
        {
            routineModel.LastModified = File.GetCreationTime(fileName);
            routineModel.Name = File.ReadAllText(fileName);
        }

        BindingContext = routineModel;
    }

    private async void SaveButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
            File.WriteAllText(routine.Id, TextEditor.Text);

        await Shell.Current.GoToAsync("..");
    }

    private async void DeleteButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            // Delete the file.
            if (File.Exists(routine.Id))
                File.Delete(routine.Id);
        }

        await Shell.Current.GoToAsync("..");
    }
}