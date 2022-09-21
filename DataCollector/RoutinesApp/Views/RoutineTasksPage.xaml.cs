namespace RoutinesApp.Views;

[QueryProperty(nameof(RoutineId), nameof(RoutineId))]
public partial class RoutineTasksPage : ContentPage
{
    string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    public RoutineTasksPage()
	{
		InitializeComponent();
        BindingContext = new Models.RoutineTasks();
    }

    public string RoutineId
    {
        get
        {
            return this.routineId;
        }
        set
        {
            this.routineId = value;
            ((Models.RoutineTasks)BindingContext).LoadRoutineTasks(value);
        }
    }

    protected override void OnAppearing()
    {
        ((Models.RoutineTasks)BindingContext).LoadRoutineTasks(this.RoutineId);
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
            var routine = (Models.RoutineTask)e.CurrentSelection[0];

            // Should navigate to "RoutineTaskPage?ItemId=XYZ"
            //await Shell.Current.GoToAsync($"{nameof(RoutineTaskPage)}?{nameof(RoutineTaskPage.RoutineId)}={routine.Id}");

            // Unselect the UI
            routineTasksCollection.SelectedItem = null;
        }
    }

    private string routineId;
}