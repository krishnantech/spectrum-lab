namespace RoutinesApp.Views;

public partial class AllRoutinesPage : ContentPage
{
    public AllRoutinesPage()
    {
        InitializeComponent();

        BindingContext = new Models.AllRoutines();
    }

    protected override void OnAppearing()
    {
        ((Models.AllRoutines)BindingContext).LoadRoutines();
    }

    private async void Add_Clicked(object sender, EventArgs e)
    {
        await Shell.Current.GoToAsync(nameof(RoutinePage));
    }

    private async void routinesCollection_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (e.CurrentSelection.Count != 0)
        {
            // Get the routine model
            var routine = (Models.Routine)e.CurrentSelection[0];

            // Should navigate to "RoutinePage?ItemId=XYZ"
            await Shell.Current.GoToAsync($"{nameof(RoutinePage)}?{nameof(RoutinePage.RoutineId)}={routine.Id}");

            // Unselect the UI
            routinesCollection.SelectedItem = null;
        }
    }

    private void OnAddRoutineInstanceButtonClicked(object sender, EventArgs e)
    {

    }

    private void OnEditRoutineInstanceButtonClicked(object sender, EventArgs e)
    {

    }
}