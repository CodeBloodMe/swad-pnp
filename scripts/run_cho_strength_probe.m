function run_cho_strength_probe(author_root, cases_path, output_path, worker, workers)
    % Check whether the author example's regularization transfers to higher noise.
    pkg load image
    fftw('threads', 1);
    addpath(fullfile(author_root, 'code'));
    addpath(cases_path);
    cases = dir(fullfile(cases_path, '04_*_541233.mat'));
    strengths = [0.01 0.03 0.10 0.30];
    if numel(cases) ~= 3 || exist(output_path, 'dir') ~= 7
        error('Expected the three fixed development cases and a prepared output directory');
    end
    for k = worker:workers:numel(cases)*numel(strengths)
        [i, j] = ind2sub([numel(cases), numel(strengths)], k);
        c = load(fullfile(cases_path, cases(i).name));
        regularization = strengths(j);
        if k == 1
            forward_image = fftconv(c.clean, c.psf);
            save('-mat-binary', fullfile(output_path, 'kernel_check.mat'), 'forward_image');
        end
        start = tic();
        estimate = cho_periodic_mask(c.blurred, c.psf, c.sigma, regularization, c.observed);
        seconds = toc(start);
        if any(~isfinite(estimate(:)))
            error('Nonfinite output on %s', cases(i).name);
        end
        path = fullfile(output_path, [sprintf('reg_%0.2f_', regularization) cases(i).name]);
        save('-mat-binary', path, 'estimate', 'seconds', 'regularization');
    end
end
