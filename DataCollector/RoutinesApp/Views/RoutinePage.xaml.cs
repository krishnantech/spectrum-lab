using System.Collections.ObjectModel;
using System.Text;
using System.Text.Json;
using RoutinesApp.Models;
using static System.Net.Mime.MediaTypeNames;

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
        string filePath = Routine.GetFilePath(appDataPath, id);

        Models.Routine routineModel = new Models.Routine();
        routineModel.Id = id;
        routineModel.Tasks = new ObservableCollection<RoutineTask>();

        if (File.Exists(filePath))
        {
            routineModel.LastModified = File.GetCreationTime(filePath);
            object deserialized = JsonSerializer.Deserialize(File.ReadAllText(filePath), typeof(Routine));
            routineModel = deserialized as Routine;
            if(routineModel != null)
            {
                routineModel.LastModified = File.GetCreationTime(filePath);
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
            File.WriteAllText(Routine.GetFilePath(appDataPath, routine.Id), GetRoutineData(routine));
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
            string filePath = Routine.GetFilePath(appDataPath, routine.Id);
            if (File.Exists(filePath))
                File.Delete(filePath);
        }

        await Shell.Current.GoToAsync("..");
    }

    private void OnNewRoutineTaskCompleted(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            RoutineTask newTask = new RoutineTask(((Entry)sender).Text);
            routine.Tasks.Add(newTask);
            ((Entry)sender).Text = String.Empty;
        }
    }

    private void Delete_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.Routine routine)
        {
            if (sender is ImageButton)
            {
                HorizontalStackLayout row = (((ImageButton)sender).Parent as HorizontalStackLayout);
                Label taskLabel = (row[0] as Label);
                string taskName = taskLabel.Text;

                routine.Tasks.Remove(routine.Tasks.Single(task => (task.Name == taskName)));
            }
        }
    }
}