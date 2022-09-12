using System.Text;
using System.Text.Json;
using RoutinesApp.Models;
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
        routineModel.Tasks = new List<string>();

        if (File.Exists(filePath))
        {
            routineModel.LastModified = File.GetCreationTime(filePath);
            object deserialized = JsonSerializer.Deserialize(File.ReadAllText(filePath), typeof(Routine));
            routineModel = deserialized as Routine;
            if(routineModel != null)
            {
                routineModel.LastModified = File.GetCreationTime(filePath);
                //routineModel.Tasks = new List<string> { "Task1", "Task10", "Task2" };
            }
            else 
            {
                throw new ArgumentException("${filePath} does not contain a valid Routine");
            }
        }

        BindingContext = routineModel;
    }

    private async void SaveButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            File.WriteAllText(GetFilePath(routine.Id), GetRoutineData(routine));
        }            

        await Shell.Current.GoToAsync("..");
    }

    private static string GetRoutineData(Routine r)
    {
        return JsonSerializer.Serialize(r);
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

    private void OnNewRoutineTaskCompleted(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            routine.Tasks.Add(((Entry)sender).Text);
        }
    }
}