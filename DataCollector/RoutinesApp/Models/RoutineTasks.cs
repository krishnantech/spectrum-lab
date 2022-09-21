using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class RoutineTasks
    {
        public ObservableCollection<RoutineTask> Tasks { get; set; } = new ObservableCollection<RoutineTask>();
        public string RoutineName { get; set; } = string.Empty;

        public void LoadRoutineTasks(string routineId)
        {
            Tasks.Clear();
            this.RoutineName = routineId;

            // Get the folder where the routines are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineTasksPath = Path.Combine(appDataPath, routineId);

            if(!Directory.Exists(routineTasksPath))
            {
                Directory.CreateDirectory(routineTasksPath);
            }
    
            // Use Linq extensions to load the *.routineTasks.txt files.
            IEnumerable<RoutineTask> routineTasks = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(routineTasksPath, "*.routineTasks.txt")

                                        // Each file is used to create a new RoutineTask
                                        .Select(filename => GetRoutineTask(filename))

                                        // With the final collection of routineTasks, order them by date
                                        .OrderBy(routineTask => routineTask.TaskTime);

            // Add each note into the ObservableCollection
            foreach (RoutineTask routineTask in routineTasks)
                Tasks.Add(routineTask);
        }

        private RoutineTask GetRoutineTask(string filename)
        {
            object deserialized = JsonSerializer.Deserialize(File.ReadAllText(filename), typeof(RoutineTask));
            RoutineTask routineTaskModel = deserialized as RoutineTask;
            if (routineTaskModel != null)
            {
                return routineTaskModel;
            }
            else
            {
                throw new ArgumentException("${filePath} does not contain a valid RoutineTask");
            }
        }
    }
}
