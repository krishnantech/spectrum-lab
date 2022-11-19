using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class RoutineTask
    {
        public RoutineTask(string name)
        {
            this.Name = name;
        }

        public string Name { get; set; }
    }

    internal class Routine
    {
        public string Id { get; set; }
        public string? Name { get; set; }
        public ObservableCollection<RoutineTask> Tasks { get; set; }
        public DateTime LastModified { get; set; }

        internal static Routine LoadRoutine(string filename)
        {
            object deserialized = JsonSerializer.Deserialize(File.ReadAllText(filename), typeof(Routine));
            Routine routineModel = deserialized as Routine;
            if (routineModel != null)
            {
                routineModel.LastModified = File.GetCreationTime(filename);
                return routineModel;
            }
            else
            {
                throw new ArgumentException("${filePath} does not contain a valid Routine");
            }
        }

        internal static string GetFilePath(string path, string routineId)
        {
            return Path.Combine(path, $"{routineId}.routines.txt");
        }
    }
}
