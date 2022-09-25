using RoutinesApp.Models;

namespace RoutinesApp.Views;

[QueryProperty(nameof(RoutineId), nameof(RoutineId))]
[QueryProperty(nameof(RoutineName), nameof(RoutineName))]
public partial class RoutineInstancesPage : ContentPage
{
    string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    public RoutineInstancesPage()
	{
		InitializeComponent();
        BindingContext = new Models.RoutineInstances();
    }

    public string RoutineId
    {
        get; set;
    }

    public string RoutineName
    {
        get; set;
    }

    protected override void OnAppearing()
    {
        ((Models.RoutineInstances)BindingContext).LoadRoutineInstances(this.RoutineId, this.RoutineName);
    }

    private async void Add_Clicked(object sender, EventArgs e)
    {
        // Should navigate to "RoutineInstanceTasksPage?RoutineId=XYZ&RoutineName=EFG&RoutineInstanceId=ABC"
        string routineInstanceId = $"{Path.GetRandomFileName()}";
        await Shell.Current.GoToAsync($"{nameof(RoutineInstanceTasksPage)}?{nameof(RoutineInstanceTasksPage.RoutineId)}={this.RoutineId}&{nameof(RoutineInstanceTasksPage.RoutineName)}={this.RoutineName}&{nameof(RoutineInstanceTasksPage.RoutineInstanceId)}={routineInstanceId}");
    }

    private async void instancesCollection_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (e.CurrentSelection.Count != 0)
        {
            // Get the routineInstance model
            var routineInstance = (Models.RoutineInstance)e.CurrentSelection[0];

            // Should navigate to "RoutineInstanceTasksPage?RoutineId=XYZ&RoutineName=EFG&RoutineInstanceId=ABC"
            await Shell.Current.GoToAsync($"{nameof(RoutineInstanceTasksPage)}?{nameof(RoutineInstanceTasksPage.RoutineId)}={this.RoutineId}&{nameof(RoutineInstanceTasksPage.RoutineName)}={this.RoutineName}&{nameof(RoutineInstanceTasksPage.RoutineInstanceId)}={routineInstance.Id}");

            // Unselect the UI
            routineInstancesCollection.SelectedItem = null;
        }
    }
}