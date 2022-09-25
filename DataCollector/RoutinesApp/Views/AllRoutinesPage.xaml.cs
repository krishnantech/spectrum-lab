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

            // Should navigate to "RoutineInstancesPage?RoutineId=XYZ&RoutineName=ABC"
            await Shell.Current.GoToAsync($"{nameof(RoutineInstancesPage)}?{nameof(RoutineInstancesPage.RoutineId)}={routine.Id}&{nameof(RoutineInstancesPage.RoutineName)}={routine.Name}");

            // Unselect the UI
            routinesCollection.SelectedItem = null;
        }
    }

    private void OnAddRoutineInstanceButtonClicked(object sender, EventArgs e)
    {
        if (sender is ImageButton)
        {
            HorizontalStackLayout row = (((ImageButton)sender).Parent as HorizontalStackLayout);
            Label idLabel = (row[0] as Label);
            string routineId = idLabel.Text;

            // Should navigate to "RoutinePage?ItemId=XYZ"
            //await Shell.Current.GoToAsync($"{nameof(RoutinePage)}?{nameof(RoutinePage.RoutineId)}={routineId}");
            throw new NotImplementedException();
        }
    }

    private async void OnEditRoutineButtonClicked(object sender, EventArgs e)
    {
        if(sender is ImageButton)
        {
            HorizontalStackLayout row = (((ImageButton)sender).Parent as HorizontalStackLayout);
            Label idLabel = (row[0] as Label);
            string routineId = idLabel.Text;

            // Should navigate to "RoutinePage?ItemId=XYZ"
            await Shell.Current.GoToAsync($"{nameof(RoutinePage)}?{nameof(RoutinePage.RoutineId)}={routineId}");
        }    
    }
}
