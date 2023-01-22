using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace RoutinesApp.Models
{
    internal class AllRoutines
    {
        public ObservableCollection<Routine> Routines { get; set; } = new ObservableCollection<Routine>();

        public AllRoutines() =>
            LoadRoutines();

        public void LoadRoutines()
        {
            Routines.Clear();

            // Get the folder where the routines are stored.
            string appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

            // Use Linq extensions to load the *.routines.txt files.
            IEnumerable<Routine> routines = Directory

                                        // Select the file names from the directory
                                        .EnumerateFiles(appDataPath, "*.routines.txt")

                                        // Each file is used to create a new Routine
                                        .Select(filename => Routine.LoadRoutine(filename))

                                        // With the final collection of routines, order them by date
                                        .OrderBy(routine => routine.LastModified);

            // Add each routine into the ObservableCollection
            foreach (Routine routine in routines)
                Routines.Add(routine);
        }
    }
}
