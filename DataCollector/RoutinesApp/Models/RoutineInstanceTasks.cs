using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class RoutineInstanceTasks
    {
        public ObservableCollection<RoutineInstanceTask> Tasks { get; set; } = new ObservableCollection<RoutineInstanceTask>();
        public string RoutineName { get; set; } = string.Empty;

        static string AppDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

        public string RoutineId { get; set; }
        public string RoutineInstanceId { get; set; }

        public RoutineInstanceTasks(string routineId, string routineName, string routineInstanceId)
        {
            this.RoutineId = routineId;
            this.RoutineName = routineName;
            this.RoutineInstanceId = routineInstanceId;
        }

        public void LoadRoutineInstanceTasks(string routineId, string routineName, string routineInstanceId)
        {
            Tasks.Clear();
            this.RoutineName = string.Concat(routineName, "_", routineInstanceId);

            // Get the folder where the routine instance's tasks are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, routineId, routineInstanceId);

            if(!Directory.Exists(routineInstanceTasksPath))
            {
                Directory.CreateDirectory(routineInstanceTasksPath);
                // hydrate tasks for a new routine instance
                this.HydrateRoutineInstanceTasksForNewRoutine(routineId, routineInstanceId);
            }
    
            // Use Linq extensions to load the *.routineInstanceTasks.txt files.
            IEnumerable<RoutineInstanceTask> routineInstanceTasks = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(routineInstanceTasksPath, "*.routineInstanceTasks.txt")

                                        // Each file is used to create a new RoutineInstanceTask
                                        .Select(filename => GetRoutineInstanceTask(filename))

                                        // With the final collection of routineTasks, order them by date
                                        .OrderBy(routineInstanceTask => routineInstanceTask.TaskTime);

            // Add each note into the ObservableCollection
            foreach (RoutineInstanceTask routineInstanceTask in routineInstanceTasks)
                Tasks.Add(routineInstanceTask);
        }

        private void HydrateRoutineInstanceTasksForNewRoutine(string routineId, string routineInstanceId)
        {
            string filePath = Routine.GetFilePath(RoutineInstanceTasks.AppDataPath, routineId);
            Models.Routine routine = Routine.LoadRoutine(filePath);
            foreach(string taskName in routine.Tasks)
            {
                string routineInstanceTaskId = $"{Path.GetRandomFileName()}";
                RoutineInstanceTask task = new RoutineInstanceTask()
                {
                    Id = routineInstanceTaskId,
                    Name = taskName,
                    RoutineId = routineId,
                    RoutineInstanceId = routineInstanceId,
                    TaskResult = Result.NotExecuted,
                    TaskTime = DateTime.Now
                };

                Tasks.Add(task);
            }
        }

        public void SaveRoutineInstanceTasks(string routineId, string routineInstanceId)
        {
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, routineId, routineInstanceId);

            foreach(var task in Tasks)
            {
                File.WriteAllText(RoutineInstanceTasks.GetFilePath(routineInstanceTasksPath, task.RoutineInstanceId), 
                    SerializeRoutineInstanceData(task));
            }
        }

        public void DeleteRoutineInstanceTasks(string routineId, string routineInstanceId)
        {
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, routineId, routineInstanceId);

            foreach (var task in Tasks)
            {
                File.WriteAllText(RoutineInstanceTasks.GetFilePath(routineInstanceTasksPath, task.RoutineInstanceId),
                    SerializeRoutineInstanceData(task));
            }
        }

        private static string SerializeRoutineInstanceData(RoutineInstanceTask routineInstanceTask)
        {
            return JsonSerializer.Serialize(routineInstanceTask);
        }

        private static string GetFilePath(string routineInstanceTasksPath, string routineInstanceId)
        {
            return Path.Combine(routineInstanceTasksPath, $"{routineInstanceId}.routineInstanceTasks.txt");
        }

        private RoutineInstanceTask GetRoutineInstanceTask(string filename)
        {
            object deserialized = JsonSerializer.Deserialize(File.ReadAllText(filename), typeof(RoutineInstanceTask));
            RoutineInstanceTask routineInstanceTaskModel = deserialized as RoutineInstanceTask;
            if (routineInstanceTaskModel != null)
            {
                return routineInstanceTaskModel;
            }
            else
            {
                throw new ArgumentException("${filePath} does not contain a valid RoutineInstanceTask");
            }
        }
    }
}
