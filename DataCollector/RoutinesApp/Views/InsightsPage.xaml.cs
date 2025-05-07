using Syncfusion.Maui.Charts;

namespace RoutinesApp.Views;

public class SuccessRate
{
    public DateTime Date { get; set; }
    public double SuccessRatePercentage { get; set; }
}

public partial class InsightsPage : ContentPage
{
    public InsightsPage()
    {
        InitializeComponent();
    }
}