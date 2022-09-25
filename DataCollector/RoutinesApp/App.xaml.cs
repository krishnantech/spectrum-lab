namespace RoutinesApp
{
    public partial class App : Application
    {
        public App()
        {
            InitializeComponent();

            MainPage = new AppShell();

            // Other pages are registered automatically by virtue of them being included in the AppShell's TabBar
            Routing.RegisterRoute(nameof(Views.NotePage), typeof(Views.NotePage));
            Routing.RegisterRoute(nameof(Views.RoutinePage), typeof(Views.RoutinePage));
            Routing.RegisterRoute(nameof(Views.RoutineInstancesPage), typeof(Views.RoutineInstancesPage));
            Routing.RegisterRoute(nameof(Views.RoutineInstanceTasksPage), typeof(Views.RoutineInstanceTasksPage));
        }
    }
}