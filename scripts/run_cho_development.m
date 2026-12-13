function run_cho_development(author_root, cases_path, output_path, worker, workers)
    % Run the released solver where supported and the periodic/mask variant on paired data.
    if nargin == 3
        worker = 1;
        workers = 1;
    end
    if worker < 1 || worker > workers
        error('Worker index must be within the batch size');
    end
    pkg load image
    fftw('threads', 1);
    addpath(fullfile(author_root, 'code'));
    addpath(cases_path);
    cases = dir(fullfile(cases_path, '*.mat'));
    if numel(cases) ~= 30 || exist(output_path, 'dir') ~= 7
        error('Expected 30 input files and a prepared output directory');
    end
    for index = worker:workers:numel(cases)
        name = cases(index).name;
        c = load(fullfile(cases_path, name));
        % Use the published demo regularizer and a shared blind noise scale.
        start = tic();
        estimate = cho_periodic_mask(c.blurred, c.psf, c.sigma, 0.003, c.observed);
        seconds = toc(start);
        save_checked(fullfile(output_path, ['periodic_mask_' name]), estimate, seconds);
        if ~c.missing
            start = tic();
            estimate = deconv_outlier(c.blurred, c.psf, c.sigma, 0.003);
            seconds = toc(start);
            save_checked(fullfile(output_path, ['released_' name]), estimate, seconds);
        end
        fprintf('Completed %s\n', name);
    end
end

function save_checked(path, estimate, seconds)
    if any(~isfinite(estimate(:)))
        error('Nonfinite release output for %s', path);
    end
    save('-mat-binary', path, 'estimate', 'seconds');
end
