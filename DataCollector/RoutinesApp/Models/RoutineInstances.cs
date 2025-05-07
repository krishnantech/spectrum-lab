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
        public string RoutineId { get; set; }
        public string RoutineName { get; set; } = string.Empty;

        public RoutineInstances(string routineId, string routineName)
        {
            this.RoutineId = routineId;
            this.RoutineName = routineName;
        }

        public void LoadRoutineInstances()
        {
            Instances.Clear();

            // Get the folder where the routines are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstancesPath = Path.Combine(appDataPath, this.RoutineId);

            if (!Directory.Exists(routineInstancesPath))
            {
                Directory.CreateDirectory(routineInstancesPath);
            }

            // Use Linq extensions to load the *.routineInstances.txt files.
            IEnumerable<RoutineInstance> routineInstances = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(routineInstancesPath, "*.routineInstance.txt")

                                        // Each file is used to create a new RoutineInstance
                                        .Select(filename => GetRoutineInstance(filename))

                                        // With the final collection of routines, order them by date
                                        .OrderBy(routineInstance => routineInstance.LastModified);

            // Add each routine instance into the ObservableCollection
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

        internal void SaveRoutineInstance(RoutineInstance routineInstance)
        {
            string routineInstanceFilePath = RoutineInstances.GetFilePath(this.RoutineId, routineInstance.Id);
            string serialized = RoutineInstances.SerializeRoutineInstance(routineInstance);
            File.WriteAllText(routineInstanceFilePath, serialized);
        }

        public static string GetFilePath(string routineId, string routineInstanceId)
        {
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstancePath = Path.Combine(appDataPath, routineId, $"{routineInstanceId}.routineInstance.txt");
            return routineInstancePath;
        }

        private static string SerializeRoutineInstance(RoutineInstance instance)
        {
            return JsonSerializer.Serialize(instance);
        }


    }
}
