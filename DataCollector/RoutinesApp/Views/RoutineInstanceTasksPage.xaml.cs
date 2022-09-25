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
        BindingContext = new Models.RoutineInstanceTasks();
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
        ((Models.RoutineInstanceTasks)BindingContext).LoadRoutineInstanceTasks(this.RoutineId, this.RoutineName, this.RoutineInstanceId);
    }

    private void Add_Clicked(object sender, EventArgs e)
    {
        throw new NotImplementedException();
    }

    private void tasksCollection_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (e.CurrentSelection.Count != 0)
        {
            // Get the routine model
            var routine = (Models.RoutineInstanceTask)e.CurrentSelection[0];

            // Should navigate to "RoutineTaskPage?ItemId=XYZ"
            //await Shell.Current.GoToAsync($"{nameof(RoutineTaskPage)}?{nameof(RoutineTaskPage.RoutineId)}={routine.Id}");

            // Unselect the UI
            routineTasksCollection.SelectedItem = null;
        }
    }
}