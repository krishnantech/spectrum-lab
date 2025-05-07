using RoutinesApp.Models;
using System.Collections.Generic;
using System.Collections.ObjectModel;

namespace RoutinesApp.Views;

[QueryProperty(nameof(RoutineId), nameof(RoutineId))]
[QueryProperty(nameof(RoutineName), nameof(RoutineName))]
public partial class RoutineInstancesPage : ContentPage
{
    string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    public RoutineInstancesPage()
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

    protected override void OnAppearing()
    {
        BindingContext = new Models.RoutineInstances(this.RoutineId, this.RoutineName);
        ((Models.RoutineInstances)BindingContext).LoadRoutineInstances();
    }

    private async void Add_Clicked(object sender, EventArgs e)
    {
        // Should navigate to "RoutineInstanceTasksPage?RoutineId=XYZ&RoutineName=EFG&RoutineInstanceId=ABC"
        string routineInstanceId = $"{Path.GetRandomFileName()}";
        RoutineInstance routineInstance = new RoutineInstance(routineInstanceId, this.RoutineId, DateTime.Now, DateTime.Now);

        ((Models.RoutineInstances)BindingContext).SaveRoutineInstance(routineInstance);
        await Shell.Current.GoToAsync($"{nameof(RoutineInstanceTasksPage)}?{nameof(RoutineInstanceTasksPage.RoutineId)}={this.RoutineId}&{nameof(RoutineInstanceTasksPage.RoutineName)}={this.RoutineName}&{nameof(RoutineInstanceTasksPage.RoutineInstanceId)}={routineInstanceId}");
    }

    private async void Insights_Clicked(object sender, EventArgs e)
    {
        var routineInstances = ((Models.RoutineInstances)BindingContext).Instances;
        var successRates = CalculateSuccessRates(routineInstances);

        var insightsPage = new InsightsPage
        {
            BindingContext = successRates
        };

        await Shell.Current.Navigation.PushAsync(insightsPage);
    }

    private List<SuccessRate> CalculateSuccessRates(IEnumerable<RoutineInstance> routineInstances)
    {
        Dictionary<string, Collection<RoutineInstanceTask>> routineInstanceTaskDetails = new Dictionary<string, Collection<RoutineInstanceTask>>();
        foreach (RoutineInstance routineInstance in routineInstances)
        {
            Collection<RoutineInstanceTask> routineInstanceTasks = Models.RoutineInstanceTasks.LoadRoutineInstanceTasks(routineInstance.RoutineId, routineInstance.Id);
            routineInstanceTaskDetails[routineInstance.Id] = (routineInstanceTasks);
        }

        // Calculate success rates over time
        var successRates = routineInstances
            .GroupBy(ri => ri.TaskTime)
            .Select(g => new SuccessRate
            {
                Date = g.Key,
                SuccessRatePercentage = g.Average(ri =>
                    {
                        var taskCount = routineInstanceTaskDetails[ri.Id].Count;
                        return taskCount == 0 ? 0 : ((routineInstanceTaskDetails[ri.Id].Count(t => t.TaskResult == Result.Success) / (double)taskCount) * 100);
                    })
            })
            .ToList();

        return successRates;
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