using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class RoutineInstances
    {
        public ObservableCollection<RoutineInstance> Instances { get; set; } = new ObservableCollection<RoutineInstance>();
        public string RoutineName { get; set; } = string.Empty;

        public void LoadRoutineInstances(string routineId, string routineName)
        {
            Instances.Clear();
            this.RoutineName = routineName;

            // Get the folder where the routines are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstancesPath = Path.Combine(appDataPath, routineId);

            // Use Linq extensions to load the *.routineInstances.txt files.
            IEnumerable<RoutineInstance> routineInstances = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(appDataPath, "*.routineInstances.txt")

                                        // Each file is used to create a new RoutineInstance
                                        .Select(filename => GetRoutineInstance(filename))

                                        // With the final collection of routines, order them by date
                                        .OrderBy(routineInstance => routineInstance.LastModified);

            // Add each note into the ObservableCollection
            foreach (RoutineInstance instance in routineInstances)
                Instances.Add(instance);
        }

        private RoutineInstance GetRoutineInstance(string filename)
        {
            object deserialized = JsonSerializer.Deserialize(File.ReadAllText(filename), typeof(RoutineInstance));
            RoutineInstance routineInstanceModel = deserialized as RoutineInstance;
            if (routineInstanceModel != null)
            {
                routineInstanceModel.LastModified = File.GetCreationTime(filename);
                return routineInstanceModel;
            }
            else
            {
                throw new ArgumentException("${filePath} does not contain a valid Routine");
            }
        }
    }
}
