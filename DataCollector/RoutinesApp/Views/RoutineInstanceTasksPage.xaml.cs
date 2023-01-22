using RoutinesApp.Models;
using System.Threading.Tasks;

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
        BindingContext = new Models.RoutineInstanceTasks(this.RoutineId, this.RoutineName, this.RoutineInstanceId, DateTime.Now);
        ((Models.RoutineInstanceTasks)BindingContext).LoadRoutineInstanceTasks();
    }

    protected override void OnDisappearing()
    {
        this.Save();
        base.OnDisappearing();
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

    private void Save()
    {
        if (BindingContext is Models.RoutineInstanceTasks routineInstanceTasks)
        {
            ((Models.RoutineInstanceTasks)BindingContext).SaveRoutineInstanceTasks();
        }
    }

    private async void DeleteButton_Clicked(object sender, EventArgs e)
    {
        if (BindingContext is Models.RoutineInstanceTasks routineInstanceTasks)
        {
            ((Models.RoutineInstanceTasks)BindingContext).DeleteRoutineInstanceTasks();
        }

        await Shell.Current.GoToAsync("..");
    }

    private void Success_Clicked(object sender, EventArgs e)
    {
        if (sender is ImageButton)
        {
            SetChoice(sender as ImageButton, Result.Success);
        }
    }

    private void Failure_Clicked(object sender, EventArgs e)
    {
        if (sender is ImageButton)
        {
            SetChoice(sender as ImageButton, Result.Failure); 
        }
    }
    
    private void SetChoice(ImageButton sender, Result result)
    {
        HorizontalStackLayout row = (((ImageButton)sender).Parent as HorizontalStackLayout);
        Label idLabel = (row[0] as Label);
        string routineInstanceTaskId = idLabel.Text;
        ((Models.RoutineInstanceTasks)BindingContext).SetTaskResult(routineInstanceTaskId, result);
        RoutineInstanceTask routineInstanceTask = ((Models.RoutineInstanceTasks)BindingContext).GetRoutineInstanceTask(routineInstanceTaskId);

        // the below is a workaround until I figure out automatic updates to MAUI UI when an ObservableCollection's properties change.

        ImageButton greenTickButton = row[2] as ImageButton;
        ImageButton redXButton = row[3] as ImageButton;
        greenTickButton.Opacity = routineInstanceTask.SuccessOpacity;
        greenTickButton.WidthRequest = routineInstanceTask.SuccessButtonDimension;
        greenTickButton.MaximumHeightRequest = routineInstanceTask.SuccessButtonDimension;
        
        redXButton.Opacity = routineInstanceTask.FailureOpacity;
        redXButton.WidthRequest = routineInstanceTask.FailureButtonDimension;
        redXButton.MaximumHeightRequest = routineInstanceTask.FailureButtonDimension;
    }
}