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
        public DateTime CreatedTime { get; set; }

        public RoutineInstanceTasks(string routineId, string routineName, string routineInstanceId, DateTime createdTime)
        {
            this.RoutineId = routineId;
            this.RoutineName = routineName;
            this.RoutineInstanceId = routineInstanceId;
            this.CreatedTime = createdTime;
        }

        public void LoadRoutineInstanceTasks()
        {
            Tasks.Clear();
            this.RoutineName = string.Concat(this.RoutineName, "_", this.RoutineInstanceId);

            // Get the folder where the routine instance's tasks are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, this.RoutineId, this.RoutineInstanceId);

            if(!Directory.Exists(routineInstanceTasksPath))
            {
                Directory.CreateDirectory(routineInstanceTasksPath);
                // hydrate tasks for a new routine instance
                this.HydrateRoutineInstanceTasksForNewRoutine();
            }
    
            // Use Linq extensions to load the *.routineInstanceTasks.txt files.
            IEnumerable<RoutineInstanceTask> routineInstanceTasks = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(routineInstanceTasksPath, "*.routineInstanceTask.txt")

                                        // Each file is used to create a new RoutineInstanceTask
                                        .Select(filename => LoadRoutineInstanceTask(filename))

                                        // With the final collection of routineTasks, order them by date
                                        .OrderBy(routineInstanceTask => routineInstanceTask.TaskTime);

            // Add each routine instance task into the ObservableCollection
            foreach (RoutineInstanceTask routineInstanceTask in routineInstanceTasks)
                Tasks.Add(routineInstanceTask);
        }

        public static Collection<RoutineInstanceTask> LoadRoutineInstanceTasks(string routineId, string routineInstanceId)
        {
            // Get the folder where the routine instance's tasks are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, routineId, routineInstanceId);

            Collection<RoutineInstanceTask> tasks = new Collection<RoutineInstanceTask>();
            if (!Directory.Exists(routineInstanceTasksPath))
            {
                return tasks;
            }

            // Use Linq extensions to load the *.routineInstanceTasks.txt files.
            IEnumerable<RoutineInstanceTask> routineInstanceTasks = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(routineInstanceTasksPath, "*.routineInstanceTask.txt")

                                        // Each file is used to create a new RoutineInstanceTask
                                        .Select(filename => LoadRoutineInstanceTask(filename))

                                        // With the final collection of routineTasks, order them by date
                                        .OrderBy(routineInstanceTask => routineInstanceTask.TaskTime);

            // Add each routine instance task into the ObservableCollection
            foreach (RoutineInstanceTask routineInstanceTask in routineInstanceTasks)
                tasks.Add(routineInstanceTask);

            return tasks;
        }

        private void HydrateRoutineInstanceTasksForNewRoutine()
        {
            string filePath = Routine.GetFilePath(RoutineInstanceTasks.AppDataPath, this.RoutineId);
            Models.Routine routine = Routine.LoadRoutine(filePath);
            foreach(RoutineTask routineTask in routine.Tasks)
            {
                string taskName = routineTask.Name;
                string routineInstanceTaskId = $"{Path.GetRandomFileName()}";
                RoutineInstanceTask task = new RoutineInstanceTask()
                {
                    Id = routineInstanceTaskId,
                    Name = taskName,
                    RoutineId = this.RoutineId,
                    RoutineInstanceId = this.RoutineInstanceId,
                    TaskResult = Result.NotExecuted,
                    TaskTime = DateTime.Now
                };

                Tasks.Add(task);
            }
        }

        public void SaveRoutineInstanceTasks()
        {
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, this.RoutineId, this.RoutineInstanceId);

            foreach(var task in Tasks)
            {
                File.WriteAllText(RoutineInstanceTasks.GetFilePath(routineInstanceTasksPath, task.Id), 
                    SerializeRoutineInstanceData(task));
            }
        }

        public void DeleteRoutineInstanceTasks()
        {
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string routineInstanceTasksPath = Path.Combine(appDataPath, this.RoutineId, this.RoutineInstanceId);

            if(Directory.Exists(routineInstanceTasksPath))
            {
                Directory.Delete(routineInstanceTasksPath, true /* bRecursive */);
            }

            string routineInstancePath = RoutineInstances.GetFilePath(this.RoutineId, this.RoutineInstanceId);
            if (File.Exists(routineInstancePath))
            {
                File.Delete(routineInstancePath);
            }
        }

        public void SetTaskResult(string routineInstanceTaskId, Result taskResult)
        {
            Tasks.Single(routineInstanceTask => routineInstanceTask.Id == routineInstanceTaskId).TaskResult = taskResult;
        }

        public RoutineInstanceTask GetRoutineInstanceTask(string routineInstanceTaskId)
        {
            return Tasks.Single(routineInstanceTask => routineInstanceTask.Id == routineInstanceTaskId);
        }

        private static string SerializeRoutineInstanceData(RoutineInstanceTask routineInstanceTask)
        {
            return JsonSerializer.Serialize(routineInstanceTask);
        }

        private static string GetFilePath(string routineInstanceTasksPath, string routineInstanceTaskId)
        {
            return Path.Combine(routineInstanceTasksPath, $"{routineInstanceTaskId}.routineInstanceTask.txt");
        }

        private static RoutineInstanceTask LoadRoutineInstanceTask(string filename)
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
