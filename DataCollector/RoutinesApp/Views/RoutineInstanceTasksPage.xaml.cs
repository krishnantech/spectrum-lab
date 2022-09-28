namespace RoutinesApp.Views;

[QueryProperty(nameof(RoutineId), nameof(RoutineId))]
[QueryProperty(nameof(RoutineName), nameof(RoutineName))]
[QueryProperty(nameof(RoutineInstanceId), nameof(RoutineInstanceId))]
public partial class RoutineInstanceTasksPage : ContentPage
{
    string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    public RoutineInstanceTasksPage()
	{
		InitializeComponent();        
    }

    public string RoutineId
    {
        get; set;
    }

    public string RoutineName
    {
        get; set;
    }
    public string RoutineInstanceId
    {
        get; set;
    }

    protected override void OnAppearing()
    {
        BindingContext = new Models.RoutineInstanceTasks(this.RoutineId, this.RoutineName, this.RoutineInstanceId);
        ((Models.RoutineInstanceTasks)BindingContext).LoadRoutineInstanceTasks(this.RoutineId, this.RoutineName, this.RoutineInstanceId);
    }

    private void tasksCollection_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (e.CurrentSelection.Count != 0)
        {
            // Get the routine model
            var routine = (Models.RoutineInstanceTask)e.CurrentSelection[0];

            // Unselect the UI
            routineTasksCollection.SelectedItem = null;
        }
    }

    private async void SaveButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.RoutineInstanceTasks routineInstanceTasks)
        {
            ((Models.RoutineInstanceTasks)BindingContext).SaveRoutineInstanceTasks(this.RoutineId, this.RoutineInstanceId);
        }

        await Shell.Current.GoToAsync("..");
    }

    private async void DeleteButton_Clicked(object sender, EventArgs e)
    {
        //if (BindingContext is Models.RoutineInstanceTasks routineInstanceTasks)
        //{
        //    // Delete the file.
        //    string filePath = Routine.GetFilePath(appDataPath, routine.Id);
        //    if (File.Exists(filePath))
        //        File.Delete(filePath);
        //}

        await Shell.Current.GoToAsync("..");
    }
}